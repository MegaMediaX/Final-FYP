/*
  ============================================================================
  Fan control code  -  FYP Mushroom Chamber, sensor controller (sensor ESP32)
  ============================================================================
  Hardware : NodeMCU-32S (sensor ESP32), esp32 Arduino core 2.0.17
  Library  : Adafruit DHT sensor library (+ Adafruit Unified Sensor)
  Step     : actuator step 2 (plan.md). Chamber fans (intake + exhaust, in
             parallel) on relay CH2, driven by CO2, air temperature and RH.
             Written 17 Dec 2026. NOT yet compiled or uploaded.
  Purpose  : keep CO2 below 1000 ppm without drying the chamber. The DHT22 and
             MH-Z14A modules are copied unchanged from automatic_control_code.
             After the bench test, the FAN CONTROL MODULE replaces the fan part
             of automatic_control_code (setFan and its rule).

  Pin map (sensor ESP32)
    DHT22       : DATA GPIO27, VCC 3V3
    MH-Z14A CO2 : TXD (green) -> GPIO16, RXD (blue) -> GPIO17, Vin 5 V, GND
    Relay IN3   : GPIO23 -> CH3 chamber fans (active HIGH, jumper on HIGH)
    Relay IN1,2,4,6,7 : GPIO18, 19, 25, 14, 13 are held LOW (OFF) by this sketch.
    Load        : 12 V + -> [F 2 A] -> COM2, NO2 -> both fans red (+),
                  both fans black (-) -> 12 V -. 1N4007 across each fan, stripe to +.

  Control rule (all in the CONTROL SETTINGS block below)
    CO2   demand ON  > 1000 ppm,  OFF < 800 ppm   -> fans in BURSTS:
          30 s ON, 120 s pause, repeated while the demand lasts. Bursts
          flush CO2 without blowing away the humidity (plan.md, design flaws),
          and the pause lets the CO2 reading settle (sensor response ~2 min).
          CO2 is ignored during the 3 min sensor warm-up.
    Temp  demand ON  > 26.0 C,    OFF <= 25.0 C   -> fans run continuously.
          Only useful when the room air is cooler than the box; set
          FAN_TEMP_ENABLED = false if the room is warmer. The cooler (ON at
          24 C) acts first, so this is a backup above the 18-25 C range.
    RH    demand ON  > 95 %,      OFF < 90 %      -> fans run continuously.
    At least 30 s between fan switches (same rule as before).
    A sensor with no valid reading gives no demand; if CO2 and DHT22 are both
    lost, the fans switch off at once. All relays OFF at boot.

  Serial Monitor 115200 baud. Every 5 s:
    ALL,airT=21.4,rh=88.0,co2=1120,co2warm=0
    CTRL,mode=AUTO,fan=1,fanWhy=CO2_BURST,dCO2=1,dT=0,dRH=0
  On every switch one event line, e.g.  FAN,ON,why=CO2_BURST,co2=1120,t=605
  Commands (type in the Serial Monitor, then Enter):
    F1 / F0  fans on / off (switches to MANUAL mode)
    A        back to automatic control
  The board starts in AUTO. Send F0 first if the fans must stay off.
  ============================================================================
*/
#include <DHT.h>

// ========================== DHT22 SENSOR MODULE =============================
// ---- configuration ----
const uint8_t  DHT_PIN              = 27;
#define        DHT_TYPE               DHT22     // change to DHT11 if a DHT11 is fitted
const uint32_t DHT_READ_INTERVAL_MS = 5000;     // DHT22 needs >= 2 s between reads
const uint8_t  DHT_MAX_FAILS        = 3;        // consecutive failures before fault

// ---- results ----
float airTemperatureC = NAN;
float airHumidityPct  = NAN;
bool  dhtSensorOk     = false;

// ---- internal ----
DHT dht(DHT_PIN, DHT_TYPE);
static uint32_t dhtLastRead  = 0;
static bool     dhtFirstRead = true;
static uint8_t  dhtFailCount = 0;

void dhtBegin() {
  dht.begin();
  dhtLastRead = millis();            // first reading after 2 s (sensor start-up time)
}

// Call every loop(). Returns true when a new reading has been attempted.
bool dhtUpdate() {
  uint32_t now = millis();
  uint32_t wait = dhtFirstRead ? 2000 : DHT_READ_INTERVAL_MS;
  if (now - dhtLastRead < wait) return false;
  dhtLastRead = now;
  dhtFirstRead = false;

  float h = dht.readHumidity();
  float t = dht.readTemperature();   // Celsius

  bool valid = !isnan(h) && !isnan(t) && h >= 0 && h <= 100 && t > -40 && t < 80;
  if (valid) {
    airTemperatureC = t;
    airHumidityPct  = h;
    dhtFailCount    = 0;
    dhtSensorOk     = true;
  } else if (++dhtFailCount >= DHT_MAX_FAILS) {
    airTemperatureC = NAN;
    airHumidityPct  = NAN;
    dhtSensorOk     = false;
  }
  return true;
}
// ======================== END OF DHT22 SENSOR MODULE ========================

// ======================== MH-Z14A CO2 MODULE ================================
// ---- configuration ----
const int      CO2_RX_PIN          = 16;      // ESP32 RX2  <- sensor TXD (green)
const int      CO2_TX_PIN          = 17;      // ESP32 TX2  -> sensor RXD (blue)
const uint32_t CO2_BAUD            = 9600;
const uint32_t CO2_READ_INTERVAL_MS = 5000;   // one reading every 5 s
const uint32_t CO2_REPLY_TIMEOUT_MS = 200;    // reply arrives in about 10 ms
const uint32_t CO2_WARMUP_MS       = 180000;  // 3 min preheat (datasheet)
const uint8_t  CO2_MAX_FAILS       = 3;
const bool     CO2_DISABLE_ABC     = true;    // closed chamber is not at 400 ppm daily

// ---- results ----
int  co2Ppm       = -1;
bool co2SensorOk  = false;
bool co2WarmingUp = true;

// ---- internal ----
HardwareSerial co2Serial(2);
static const uint8_t CO2_CMD_READ[9]    = {0xFF, 0x01, 0x86, 0, 0, 0, 0, 0, 0x79};
static const uint8_t CO2_CMD_ABC_OFF[9] = {0xFF, 0x01, 0x79, 0, 0, 0, 0, 0, 0x86};
enum Co2State { CO2_IDLE, CO2_WAIT_REPLY };
static Co2State co2State    = CO2_IDLE;
static uint32_t co2LastTime = 0;
static uint32_t co2StartMs  = 0;
static uint8_t  co2Buf[9];
static uint8_t  co2BufLen   = 0;
static uint8_t  co2FailCnt  = 0;

static uint8_t co2Checksum(const uint8_t *p) {   // datasheet: (~sum of bytes 1..7) + 1
  uint8_t s = 0;
  for (int i = 1; i < 8; i++) s += p[i];
  return (uint8_t)(~s + 1);
}

static void co2Fail() {
  if (++co2FailCnt >= CO2_MAX_FAILS) { co2Ppm = -1; co2SensorOk = false; }
}

void co2Begin() {
  co2Serial.begin(CO2_BAUD, SERIAL_8N1, CO2_RX_PIN, CO2_TX_PIN);
  co2StartMs = millis();
  if (CO2_DISABLE_ABC) co2Serial.write(CO2_CMD_ABC_OFF, 9);
  co2LastTime = millis() - CO2_READ_INTERVAL_MS + 1000;   // first request after 1 s
}

// Call every loop(). Returns true when a new reading (or failure) is available.
bool co2Update() {
  uint32_t now = millis();
  co2WarmingUp = (now - co2StartMs) < CO2_WARMUP_MS;

  if (co2State == CO2_IDLE) {
    if (now - co2LastTime < CO2_READ_INTERVAL_MS) return false;
    while (co2Serial.available()) co2Serial.read();         // flush old bytes
    co2Serial.write(CO2_CMD_READ, 9);
    co2LastTime = now; co2BufLen = 0; co2State = CO2_WAIT_REPLY;
    return false;
  }

  // CO2_WAIT_REPLY: collect 9 bytes starting with 0xFF 0x86
  while (co2Serial.available() && co2BufLen < 9) {
    uint8_t b = co2Serial.read();
    if (co2BufLen == 0 && b != 0xFF) continue;
    if (co2BufLen == 1 && b != 0x86) { co2BufLen = 0; continue; }
    co2Buf[co2BufLen++] = b;
  }
  if (co2BufLen == 9) {
    co2State = CO2_IDLE;
    if (co2Checksum(co2Buf) == co2Buf[8]) {
      int ppm = co2Buf[2] * 256 + co2Buf[3];
      if (ppm >= 0 && ppm <= 10000) { co2Ppm = ppm; co2SensorOk = true; co2FailCnt = 0; }
      else co2Fail();
    } else co2Fail();
    return true;
  }
  if (now - co2LastTime > CO2_REPLY_TIMEOUT_MS) {            // no / short reply
    co2State = CO2_IDLE; co2Fail();
    return true;
  }
  return false;
}
// ====================== END OF MH-Z14A CO2 MODULE ===========================

// ========================== FAN CONTROL MODULE ==============================
// ---- relay pins and polarity ----
const uint8_t RELAY_FANS_PIN     = 23;                       // CH3
const uint8_t RELAY_OTHER_PINS[] = {18, 19, 25, 13, 14};     // CH1, CH2, CH4, CH7, CH6, held OFF here
const bool    RELAY_ACTIVE_LOW   = false;  // jumpers on HIGH: relay ON when the input is HIGH

// ---- CONTROL SETTINGS (change the targets here) ----
const int      CO2_FAN_ON_PPM    = 1000;    // CO2 demand ON above this
const int      CO2_FAN_OFF_PPM   = 800;     // CO2 demand OFF below this
const float    RH_FAN_ON_PCT     = 95.0;    // too wet: demand ON above this
const float    RH_FAN_OFF_PCT    = 90.0;    //          demand OFF below this
const bool     FAN_TEMP_ENABLED  = true;    // false if the room is warmer than the box
const float    T_FAN_ON_C        = 26.0;    // too warm: demand ON above this
const float    T_FAN_OFF_C       = 25.0;    //           demand OFF at/below this
const uint32_t FAN_MIN_SWITCH_MS = 30000;   // at least 30 s between switches
const uint32_t FAN_BURST_ON_MS   = 30000;   // CO2 burst: fans ON 30 s
const uint32_t FAN_BURST_OFF_MS  = 120000;  //            then pause 120 s
const uint32_t CONTROL_INTERVAL_MS = 1000;  // control decision once per second

// ---- results / state ----
bool        fanOn      = false;
bool        manualMode = false;
bool        co2Demand = false, tDemand = false, rhDemand = false;
const char *fanWhy     = "BOOT";

// ---- internal ----
static uint32_t ctrlLast = 0, fanChanged = 0;
static bool     fanBurstPause = false;     // fans are OFF in a CO2 burst pause

static void relayWrite(uint8_t pin, bool on) {
  digitalWrite(pin, (on ^ RELAY_ACTIVE_LOW) ? HIGH : LOW);
}

void fanBegin() {
  relayWrite(RELAY_FANS_PIN, false);          // set the OFF level first (no click at boot)
  pinMode(RELAY_FANS_PIN, OUTPUT);
  relayWrite(RELAY_FANS_PIN, false);
  for (uint8_t i = 0; i < sizeof(RELAY_OTHER_PINS); i++) {
    relayWrite(RELAY_OTHER_PINS[i], false);
    pinMode(RELAY_OTHER_PINS[i], OUTPUT);
    relayWrite(RELAY_OTHER_PINS[i], false);
  }
  fanChanged = millis() - FAN_MIN_SWITCH_MS;  // first switch allowed at once
}

// Switch the relay and print one event line (used for the test graph).
static void fanSwitch(bool on, uint32_t now, const char *why) {
  fanOn = on; fanChanged = now; fanWhy = why;
  relayWrite(RELAY_FANS_PIN, on);
  Serial.printf("FAN,%s,why=%s,", on ? "ON" : "OFF", why);
  if (co2SensorOk) Serial.printf("co2=%d,", co2Ppm); else Serial.print("co2=ERR,");
  if (dhtSensorOk) Serial.printf("airT=%.1f,rh=%.1f,", airTemperatureC, airHumidityPct);
  else Serial.print("airT=ERR,rh=ERR,");
  Serial.printf("t=%lu\n", (unsigned long)(now / 1000));
}

// Hysteresis: the demand turns on above 'on', and off again below 'off'.
static bool demand(bool valid, bool active, float v, float on, float off, bool offInclusive) {
  if (!valid) return false;
  if (!active) return v > on;
  return offInclusive ? !(v <= off) : !(v < off);
}

// Call every loop().
void fanUpdate() {
  uint32_t now = millis();
  if (manualMode) return;
  if (now - ctrlLast < CONTROL_INTERVAL_MS) return;
  ctrlLast = now;

  bool co2Valid = co2SensorOk && !co2WarmingUp;
  bool dhtValid = dhtSensorOk;
  co2Demand = demand(co2Valid, co2Demand, co2Ppm, CO2_FAN_ON_PPM, CO2_FAN_OFF_PPM, false);
  rhDemand  = demand(dhtValid, rhDemand, airHumidityPct, RH_FAN_ON_PCT, RH_FAN_OFF_PCT, false);
  tDemand   = FAN_TEMP_ENABLED &&
              demand(dhtValid, tDemand, airTemperatureC, T_FAN_ON_C, T_FAN_OFF_C, true);

  // ---- both sensors lost: off at once ----
  if (!co2Valid && !dhtValid) {
    fanBurstPause = false;
    if (fanOn) fanSwitch(false, now, "SENSOR_ERR");
    return;
  }

  bool canSwitch = now - fanChanged >= FAN_MIN_SWITCH_MS;

  // ---- temperature or humidity too high: continuous ----
  if (tDemand || rhDemand) {
    fanBurstPause = false;
    if (!fanOn && canSwitch) fanSwitch(true, now, tDemand ? (rhDemand ? "TEMP+RH" : "TEMP") : "RH");
    else if (fanOn) fanWhy = tDemand ? (rhDemand ? "TEMP+RH" : "TEMP") : "RH";
    return;
  }

  // ---- CO2 too high: bursts ----
  if (co2Demand) {
    if (fanOn) {
      if (now - fanChanged >= FAN_BURST_ON_MS && canSwitch) {
        fanSwitch(false, now, "CO2_PAUSE");
        fanBurstPause = true;
      }
    } else if (fanBurstPause ? (now - fanChanged >= FAN_BURST_OFF_MS) : canSwitch) {
      fanSwitch(true, now, "CO2_BURST");
      fanBurstPause = false;
    }
    return;
  }

  // ---- no demand ----
  fanBurstPause = false;
  if (fanOn && canSwitch) fanSwitch(false, now, "OK");
}

// Serial commands (see header). Same scheme as automatic_control_code.
void fanSerialCommands() {
  static char buf[8]; static uint8_t len = 0;
  while (Serial.available()) {
    char c = Serial.read();
    if (c != '\n' && c != '\r') { if (len < sizeof(buf) - 1) buf[len++] = toupper(c); continue; }
    if (len == 0) continue;
    buf[len] = 0; len = 0;
    uint32_t now = millis();
    if (!strcmp(buf, "A")) { manualMode = false; fanBurstPause = false; Serial.println("MODE,AUTO"); continue; }
    if      (!strcmp(buf, "F1")) { manualMode = true; if (!fanOn) fanSwitch(true, now, "MANUAL"); }
    else if (!strcmp(buf, "F0")) { manualMode = true; if (fanOn)  fanSwitch(false, now, "MANUAL"); }
    else { Serial.printf("CMD,unknown=%s\n", buf); continue; }
    Serial.printf("MODE,MANUAL,cmd=%s\n", buf);
  }
}
// ======================== END OF FAN CONTROL MODULE =========================

// ---------------------------------------------------------------------------
// Main program
// ---------------------------------------------------------------------------
const uint32_t SUMMARY_INTERVAL_MS = 5000;
static uint32_t lastSummary = 0;

void setup() {
  fanBegin();                  // relays OFF first, before anything else
  Serial.begin(115200);
  delay(500);
  Serial.println();
  Serial.println("=== FYP sensor board: fan control (step 2) ===");
  Serial.println("CO2 warming up for 3 min: fans ignore CO2 until then. Send F0 to hold them off.");
  dhtBegin();
  co2Begin();
}

void loop() {
  dhtUpdate();
  co2Update();
  fanSerialCommands();
  fanUpdate();

  uint32_t now = millis();
  if (now - lastSummary < SUMMARY_INTERVAL_MS) return;
  lastSummary = now;

  Serial.print("ALL,");
  if (dhtSensorOk) Serial.printf("airT=%.1f,rh=%.1f,", airTemperatureC, airHumidityPct);
  else Serial.print("airT=ERR,rh=ERR,");
  if (co2SensorOk) Serial.printf("co2=%d,", co2Ppm); else Serial.print("co2=ERR,");
  Serial.printf("co2warm=%d\n", co2WarmingUp ? 1 : 0);
  Serial.printf("CTRL,mode=%s,fan=%d,fanWhy=%s,dCO2=%d,dT=%d,dRH=%d\n",
                manualMode ? "MANUAL" : "AUTO", fanOn, fanWhy, co2Demand, tDemand, rhDemand);
}
