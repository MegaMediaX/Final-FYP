/*
  ============================================================================
  Heat / cool control code  -  FYP Mushroom Chamber, sensor controller (sensor ESP32)
  ============================================================================
  Version 1, 19 Dec 2026. Based on automatic_control_code (16 Dec).
  Relay map 19 Dec 2026: CH4 hot-side fans (GPIO25), CH5 camera LED (camera board GPIO27, not this board),
  CH6 heating = TEC C+D reversed (IN6 <- GPIO14), CH7 cooling = TEC A+B (IN7 <- GPIO13).
  Change: TEC half 2 (CH6, modules C+D) is wired with REVERSED polarity and is now
  the HEATER. TEC half 1 (CH7, modules A+B) is the cooler. They are never ON together.
  Everything else (sensors, fans, humidifier, pump, commands) is unchanged.
  Hardware : NodeMCU-32S (sensor ESP32), esp32 Arduino core 2.0.17
  Libraries: OneWire 2.3.8, DallasTemperature 4.0.6, Adafruit DHT sensor library
  Purpose  : read all sensors and switch the actuators automatically (closed loop):
               fans       <- CO2 (and humidity too high)
               humidifier <- air humidity (DHT22)
               cooler / heater <- temperature: DS18B20 average (tavg), DHT22 air as backup
               pump       <- soil moisture (short pulses)
             The four sensor modules are copied unchanged from the tested codes
             (temperature, humidity, soil moisture, CO2 / all_sensors_code).

  Pin map (sensor ESP32)
    DS18B20 x2  : DATA GPIO33 (4.7 kOhm pull-up to 3V3), VCC 3V3
    DHT22       : DATA GPIO27, VCC 3V3
    Soil probe 1: AO GPIO34   | Soil probe 2: AO GPIO35   | both module VCC from GPIO26 (switched)
    MH-Z14A CO2 : TXD (green) -> GPIO16, RXD (blue) -> GPIO17, Vin 5V, GND
    Relay board: 8-channel 5 V opto board (SRD-05VDC-SL-C), High/Low level trigger, channels 1-4, 6 and 7 used (CH5 = camera LED, camera board),
    trigger jumpers of CH1-CH4 on HIGH. DC+ = 5 V, DC- = GND.
    Relay IN1 humidifier GPIO18 | IN2 fans (intake + exhaust) GPIO19 | IN3 pump GPIO23 | IN4 cooler hot-side fans GPIO25 | IN7 TEC half 1 GPIO13 | IN6 TEC half 2 GPIO14
    WARNING: OLD MAP. The box now has the PUMP on CH2 (GPIO19) and the FANS on CH3 (GPIO23). Do not upload until the code is changed.
    All GND joined. In the chamber the relay board DC+ comes from the 5 V buck, not from the ESP32 USB.

  Control limits (all in the CONTROL SETTINGS block below, easy to change)
    Fans       ON  CO2 > 1000 ppm  or RH > 95 %     OFF  CO2 < 800 ppm and RH < 90 %
    Humidifier ON  RH  < 85 %                       OFF  RH >= 90 %
    Cooling    ON  T   > 25.0 C                     OFF  T <= 18.0 C  (CH4 fans + CH7, min 3 min ON / 3 min OFF)
    Heating    ON  T   < 18.0 C                     OFF  T >= 20.0 C  (CH4 fans + CH6, max 5 min ON then 3 min rest)
    Cooling and heating: never together, and 10 min wait before switching from one mode to the other.
    Over-temperature: T > 27.0 C stops the heater and prints ALERT,HIGH_TEMP. T < 16.0 C for 10 min: ALERT,LOW_TEMP.
    Pump       5 s pulse when soil < 60 %, then at least 10 min before the next pulse
    A device whose sensor has no valid reading is switched OFF (fail-safe).

  Serial Monitor 115200 baud. Every 5 s:
    ALL,t1=..,t2=..,tavg=..,airT=..,rh=..,soil1=..,soil2=..,soil=..,co2=..,co2warm=..
    CTRL,mode=AUTO,fan=1,hum=0,cool=0,heat=0,cfan=0,tec1=0,tec2=0,pump=0,fanWhy=CO2,tmode=IDLE,tctl=21.4,why=-
  Manual test commands (type in the Serial Monitor, then Enter):
    F1 / F0  fans on/off      H1 / H0  humidifier on/off
    C1 / C0  cooling on/off  (sequence: hot-side fans, after 10 s TEC half 1; fans run on 60 s after)
    HT1/HT0  heating on/off  (sequence: hot-side fans, after 10 s TEC half 2 (reversed); fans run on 60 s after)
    CF1/CF0  cooler hot-side fans only
    CA1/CA0  TEC half 1 = cooling (needs CF1 first, refused while TEC half 2 is ON)
    CB1/CB0  TEC half 2 = heating (needs CF1 first, refused while TEC half 1 is ON)
    P        one 5 s pump pulse
    P<n>     pump pulse of n seconds (1-30), e.g. P10     P0  pump off now
    A        back to automatic control
  Any manual command switches the board to MANUAL mode until A is sent.
  ============================================================================
*/
#include <OneWire.h>
#include <DallasTemperature.h>
#include <DHT.h>

// ===================== DS18B20 TEMPERATURE MODULE ===========================
// ---- configuration ----
const uint8_t  DS_PIN              = 33;
const uint8_t  DS_EXPECTED_PROBES  = 2;
const uint8_t  DS_MAX_PROBES       = 4;
const uint8_t  DS_RESOLUTION_BITS  = 12;     // 0.0625 C steps, 750 ms conversion
const uint32_t DS_READ_INTERVAL_MS = 5000;   // one container reading every 5 s
const uint32_t DS_CONVERT_TIME_MS  = 800;    // >= 750 ms for 12-bit
const uint32_t DS_RESCAN_MS        = 10000;  // re-scan the bus if no probe found

// ---- results ----
float   containerTemperatureC            = NAN;
float   probeTemperatureC[DS_MAX_PROBES] = {NAN, NAN, NAN, NAN};
uint8_t dsProbeCount                     = 0;
uint8_t dsValidCount                     = 0;
bool    dsSensorOk                       = false;

// ---- internal ----
OneWire           dsWire(DS_PIN);
DallasTemperature dsBus(&dsWire);
static DeviceAddress dsAddr[DS_MAX_PROBES];
enum DsState { DS_IDLE, DS_CONVERTING };
static DsState  dsState    = DS_IDLE;
static uint32_t dsLastTime = 0;

static void dsScan() {
  dsBus.begin();
  dsBus.setResolution(DS_RESOLUTION_BITS);
  dsBus.setWaitForConversion(false);          // non-blocking conversions
  dsProbeCount = 0;
  int n = dsBus.getDeviceCount();
  for (int i = 0; i < n && dsProbeCount < DS_MAX_PROBES; i++)
    if (dsBus.getAddress(dsAddr[dsProbeCount], i)) dsProbeCount++;
}

void dsBegin() {
  dsScan();
  dsLastTime = millis() - DS_READ_INTERVAL_MS; // first reading starts at once
}

// Call every loop(). Returns true when a new container reading is ready.
bool dsUpdate() {
  uint32_t now = millis();

  if (dsProbeCount == 0) {                     // nothing on the bus: retry slowly
    if (now - dsLastTime >= DS_RESCAN_MS) { dsLastTime = now; dsScan(); }
    containerTemperatureC = NAN; dsValidCount = 0; dsSensorOk = false;
    return false;
  }

  if (dsState == DS_IDLE) {
    if (now - dsLastTime < DS_READ_INTERVAL_MS) return false;
    dsBus.requestTemperatures();               // all probes convert together
    dsLastTime = now;
    dsState = DS_CONVERTING;
    return false;
  }

  if (now - dsLastTime < DS_CONVERT_TIME_MS) return false;
  dsState = DS_IDLE;

  float sum = 0; dsValidCount = 0;
  for (uint8_t i = 0; i < dsProbeCount; i++) {
    float t = dsBus.getTempC(dsAddr[i]);
    // -127 = probe disconnected, 85 = power-on value (no real conversion)
    bool valid = (t != DEVICE_DISCONNECTED_C) && (t != 85.0f) && t > -55 && t < 125;
    probeTemperatureC[i] = valid ? t : NAN;
    if (valid) { sum += t; dsValidCount++; }
  }
  containerTemperatureC = dsValidCount ? sum / dsValidCount : NAN;
  dsSensorOk = dsValidCount > 0;
  if (!dsSensorOk) dsProbeCount = 0;           // force a re-scan next time
  return true;
}
// =================== END OF DS18B20 TEMPERATURE MODULE ======================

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

// ======================= SOIL MOISTURE SENSOR MODULE ========================
// ---- configuration ----
const uint8_t  SOIL_PWR_PIN     = 26;              // VCC of both modules (switched)
const uint8_t  SOIL_PROBES      = 2;
const uint8_t  SOIL_AO_PIN[SOIL_PROBES]  = {34, 35};
const int      SOIL_DRY_RAW[SOIL_PROBES] = {4095, 4095};   // raw value = 0 %   (probe 1, probe 2)
const int      SOIL_WET_RAW[SOIL_PROBES] = {1331, 1734};   // raw value = 100 % (probe 1, probe 2)
uint32_t       soilReadIntervalMs = 60000;         // one reading per minute in the project
const uint16_t SOIL_SETTLE_MS   = 150;             // power-on settling time
const uint8_t  SOIL_SAMPLES     = 10;              // samples averaged per probe per reading
const int      SOIL_FAULT_RAW   = 50;              // below this = wiring/power fault

// ---- results (read these from the rest of the program) ----
int     soilProbeRaw[SOIL_PROBES]     = {-1, -1};
int     soilProbePercent[SOIL_PROBES] = {-1, -1};
int     soilMoisturePercent = -1;
uint8_t soilValidCount      = 0;
bool    soilSensorOk        = false;

// ---- internal state ----
enum SoilState : uint8_t { SOIL_IDLE, SOIL_SETTLING };
static SoilState soilState     = SOIL_IDLE;
static uint32_t  soilLastRead  = 0;
static uint32_t  soilPowerOnAt = 0;
static bool      soilFirstRead = true;

void soilBegin() {
  pinMode(SOIL_PWR_PIN, OUTPUT);
  digitalWrite(SOIL_PWR_PIN, LOW);                 // probes unpowered between readings
  analogReadResolution(12);                        // 0..4095
  for (uint8_t p = 0; p < SOIL_PROBES; p++)
    analogSetPinAttenuation(SOIL_AO_PIN[p], ADC_11db);   // 0..3.3 V input range
}

int soilRawToPercent(uint8_t p, int raw) {
  long pct = (long)(SOIL_DRY_RAW[p] - raw) * 100L / (SOIL_DRY_RAW[p] - SOIL_WET_RAW[p]);
  return (int)constrain(pct, 0L, 100L);
}

// Call every loop(). Returns true when a new reading has just been completed.
bool soilUpdate() {
  uint32_t now = millis();

  if (soilState == SOIL_IDLE) {
    if (soilFirstRead || now - soilLastRead >= soilReadIntervalMs) {
      digitalWrite(SOIL_PWR_PIN, HIGH);            // power both modules
      soilPowerOnAt = now;
      soilState = SOIL_SETTLING;
    }
    return false;
  }

  // SOIL_SETTLING: wait for the module outputs to settle, then sample both probes
  if (now - soilPowerOnAt < SOIL_SETTLE_MS) return false;

  int sumPct = 0;
  soilValidCount = 0;
  for (uint8_t p = 0; p < SOIL_PROBES; p++) {
    long sum = 0;
    for (uint8_t i = 0; i < SOIL_SAMPLES; i++) sum += analogRead(SOIL_AO_PIN[p]);
    soilProbeRaw[p] = (int)(sum / SOIL_SAMPLES);
    bool ok = soilProbeRaw[p] >= SOIL_FAULT_RAW;
    soilProbePercent[p] = ok ? soilRawToPercent(p, soilProbeRaw[p]) : -1;
    if (ok) { sumPct += soilProbePercent[p]; soilValidCount++; }
  }
  digitalWrite(SOIL_PWR_PIN, LOW);                 // power off again (limits corrosion)

  soilSensorOk        = soilValidCount > 0;
  soilMoisturePercent = soilSensorOk ? (sumPct + soilValidCount / 2) / soilValidCount : -1;

  soilLastRead  = now;
  soilFirstRead = false;
  soilState     = SOIL_IDLE;
  return true;
}
// ===================== END OF SOIL MOISTURE SENSOR MODULE ===================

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

// ========================= ACTUATOR CONTROL MODULE ==========================
// ---- relay pins and polarity ----
const uint8_t RELAY_HUMIDIFIER_PIN = 18;
const uint8_t RELAY_FANS_PIN       = 19;
const uint8_t RELAY_PUMP_PIN       = 23;
const uint8_t RELAY_COOLER_FAN_PIN = 25;     // CH4: the 4 hot-side fans of the cooler (12 V, 0.8 A)
const uint8_t RELAY_TEC1_PIN       = 13;     // CH7: TEC modules A+B = COOLING (12 V, about 7.8 A)
const uint8_t RELAY_TEC2_PIN       = 14;     // CH6: TEC modules C+D, polarity REVERSED = HEATING (12 V, about 7.8 A)
const bool    RELAY_ACTIVE_LOW     = false;  // 8-ch High/Low trigger board, jumpers set to HIGH:
                                             // relay ON when the input is HIGH (3.3 V), OFF when LOW or floating

// ---- CONTROL SETTINGS (change the targets here) ----
const int      CO2_FAN_ON_PPM       = 1000;   // fans ON above this
const int      CO2_FAN_OFF_PPM      = 800;    // fans OFF below this
const float    RH_FAN_ON_PCT        = 95.0;   // too wet: fans ON above this
const float    RH_FAN_OFF_PCT       = 90.0;   //          fans OFF below this
const float    RH_HUM_ON_PCT        = 85.0;   // humidifier ON below this
const float    RH_HUM_OFF_PCT       = 90.0;   // humidifier OFF at/above this
const float    T_COOL_ON_C          = 25.0;   // cooling ON above this (required range 18-25 C)
const float    T_COOL_OFF_C         = 18.0;   // cooling OFF at/below this
const float    T_HEAT_ON_C          = 18.0;   // heating ON below this
const float    T_HEAT_OFF_C         = 20.0;   // heating OFF at/above this
const float    T_HIGH_ALERT_C       = 27.0;   // above this: heater OFF at once + ALERT,HIGH_TEMP
const float    T_LOW_ALERT_C        = 16.0;   // below this for T_LOW_ALERT_MS: ALERT,LOW_TEMP
const uint32_t T_LOW_ALERT_MS       = 600000; // 10 min
const bool     TEMP_USE_DS_AVERAGE  = true;   // true: DS18B20 average (tavg) first, DHT22 air as backup
                                              // false: DHT22 air first, DS18B20 average as backup
const int      SOIL_PUMP_ON_PCT     = 60;     // pump pulse when soil moisture below this
const uint32_t PUMP_PULSE_MS        = 5000;   // pulse length (5 s, changed from 2 s on 2026-12-15)
const uint32_t PUMP_LOCKOUT_MS      = 600000; // 10 min between pulses (water must soak in)
const uint32_t COOLER_MIN_ON_MS     = 180000; // 3 min: protects the Peltier modules
const uint32_t COOLER_MIN_OFF_MS    = 180000;
const uint32_t HEAT_MAX_ON_MS       = 300000; // heater ON at most 5 min in one go (it is 10-20x stronger than needed)
const uint32_t HEAT_REST_MS         = 180000; // then at least 3 min OFF
const uint32_t MODE_CHANGE_WAIT_MS  = 600000; // 10 min between cooling and heating (either way)
const uint32_t COOLER_FAN_LEAD_MS   = 10000;  // hot-side fans run this long before TEC half 1 starts
const uint32_t COOLER_TEC_STAGGER_MS = 2000;  // TEC half 2 starts this long after half 1 (limits inrush)
const uint32_t COOLER_FAN_RUNON_MS  = 60000;  // hot-side fans keep running this long after the TECs stop
const uint32_t FAN_HUM_MIN_SWITCH_MS = 30000; // fans / humidifier: at least 30 s between changes
const uint32_t CONTROL_INTERVAL_MS  = 1000;   // control decision once per second

// ---- results / state ----
bool fanOn = false, humOn = false, coolOn = false, heatOn = false, pumpOn = false;
bool coolFanOn = false, tec1On = false, tec2On = false;   // real state of the 3 cooler relays
bool coolDirect = false;                                    // manual CF/CA/CB test: sequence is bypassed
bool manualMode = false;
const char *fanReason = "-";
float controlTemperatureC = NAN;              // temperature used for cooling and heating
const char *thermWhy = "-";                   // why the last cooling/heating decision was taken
bool highTempAlert = false, lowTempAlert = false;

// ---- internal ----
static uint32_t ctrlLast = 0, fanChanged = 0, humChanged = 0, coolChanged = 0, coolSeqStart = 0;
static uint32_t heatChanged = 0, lastCoolStop = 0, lastHeatStop = 0, lowSince = 0;
static bool     coolEverRun = false, heatEverRun = false;
static uint32_t pumpStart = 0, pumpLastPulse = 0, pumpPulseMs = 5000;
static bool     pumpEverRun = false;

static void relayWrite(uint8_t pin, bool on) {
  digitalWrite(pin, (on ^ RELAY_ACTIVE_LOW) ? HIGH : LOW);
}

void ctrlBegin() {
  const uint8_t pins[6] = {RELAY_HUMIDIFIER_PIN, RELAY_FANS_PIN, RELAY_PUMP_PIN,
                           RELAY_COOLER_FAN_PIN, RELAY_TEC1_PIN, RELAY_TEC2_PIN};
  for (uint8_t i = 0; i < 6; i++) {
    relayWrite(pins[i], false);                 // set the OFF level first (no click at boot)
    pinMode(pins[i], OUTPUT);
    relayWrite(pins[i], false);
  }
  uint32_t now = millis();
  fanChanged = humChanged = now - FAN_HUM_MIN_SWITCH_MS;
  coolChanged = now - COOLER_MIN_OFF_MS;
  heatChanged = now - HEAT_REST_MS;
}

static void setFan(bool on, uint32_t now, bool force = false) {
  if (on == fanOn) return;
  if (!force && now - fanChanged < FAN_HUM_MIN_SWITCH_MS) return;
  fanOn = on; fanChanged = now; relayWrite(RELAY_FANS_PIN, on);
}
static void setHum(bool on, uint32_t now, bool force = false) {
  if (on == humOn) return;
  if (!force && now - humChanged < FAN_HUM_MIN_SWITCH_MS) return;
  humOn = on; humChanged = now; relayWrite(RELAY_HUMIDIFIER_PIN, on);
}
static void setCoolFan(bool on) { coolFanOn = on; relayWrite(RELAY_COOLER_FAN_PIN, on); }
static void setTec1(bool on)    { if (on && tec2On) return; tec1On = on; relayWrite(RELAY_TEC1_PIN, on); }  // never with TEC 2
static void setTec2(bool on)    { if (on && tec1On) return; tec2On = on; relayWrite(RELAY_TEC2_PIN, on); }  // never with TEC 1

// Cooling (CH7) and heating (CH6). Only one of coolOn / heatOn can be true.
static void setCool(bool on, uint32_t now, bool force = false) {
  if (on == coolOn) return;
  if (on && heatOn) return;                                    // interlock
  if (!force) {
    uint32_t minTime = coolOn ? COOLER_MIN_ON_MS : COOLER_MIN_OFF_MS;
    if (now - coolChanged < minTime) return;
    if (on && heatEverRun && now - lastHeatStop < MODE_CHANGE_WAIT_MS) return;  // 10 min after heating
  }
  coolOn = on; coolChanged = now; coolSeqStart = now; coolDirect = false;
  if (on) coolEverRun = true; else lastCoolStop = now;
  Serial.printf("THERM,COOL_%s,T=%.2f\n", on ? "ON" : "OFF", controlTemperatureC);
}
static void setHeat(bool on, uint32_t now, bool force = false) {
  if (on == heatOn) return;
  if (on && coolOn) return;                                    // interlock
  if (!force && on) {
    if (now - heatChanged < HEAT_REST_MS) return;              // rest after the last heating burst
    if (coolEverRun && now - lastCoolStop < MODE_CHANGE_WAIT_MS) return;        // 10 min after cooling
  }
  heatOn = on; heatChanged = now; coolSeqStart = now; coolDirect = false;
  if (on) heatEverRun = true; else lastHeatStop = now;
  Serial.printf("THERM,HEAT_%s,T=%.2f\n", on ? "ON" : "OFF", controlTemperatureC);
}

// TEC sequence, called every loop. Safety rule: a TEC relay is ON only while the hot-side fans run.
// Cooling uses TEC half 1 (CH7), heating uses TEC half 2 (CH6, reversed). Never both.
static void coolSequence(uint32_t now) {
  if (coolDirect) {                               // manual test of single relays
    if (!coolFanOn) { if (tec1On) setTec1(false); if (tec2On) setTec2(false); }
    return;
  }
  uint32_t t = now - coolSeqStart;
  if (coolOn || heatOn) {
    if (!coolFanOn) setCoolFan(true);
    bool run = t >= COOLER_FAN_LEAD_MS;
    if (coolOn) { if (tec2On) setTec2(false); if (run != tec1On) setTec1(run); }
    else        { if (tec1On) setTec1(false); if (run != tec2On) setTec2(run); }
  } else {
    if (tec1On) setTec1(false);
    if (tec2On) setTec2(false);
    if (coolFanOn && t >= COOLER_FAN_RUNON_MS) setCoolFan(false);
  }
}
static void startPump(uint32_t now, uint32_t ms = PUMP_PULSE_MS) {
  pumpPulseMs = ms;
  pumpOn = true; pumpStart = now; pumpLastPulse = now; pumpEverRun = true;
  relayWrite(RELAY_PUMP_PIN, true);
}

// Call every loop(). The pump pulse is timed here even in manual mode.
void ctrlUpdate() {
  uint32_t now = millis();
  if (pumpOn && now - pumpStart >= pumpPulseMs) { pumpOn = false; relayWrite(RELAY_PUMP_PIN, false); }
  coolSequence(now);
  if (manualMode) return;
  if (now - ctrlLast < CONTROL_INTERVAL_MS) return;
  ctrlLast = now;

  // ---- fans: CO2 too high OR humidity too high ----
  bool co2Valid = co2SensorOk && !co2WarmingUp;
  bool rhValid  = dhtSensorOk;
  bool co2High  = co2Valid && (fanOn ? co2Ppm >= CO2_FAN_OFF_PPM : co2Ppm > CO2_FAN_ON_PPM);
  bool rhHigh   = rhValid  && (fanOn ? airHumidityPct >= RH_FAN_OFF_PCT : airHumidityPct > RH_FAN_ON_PCT);
  bool wantFan  = co2High || rhHigh;
  fanReason = co2High ? (rhHigh ? "CO2+RH" : "CO2") : (rhHigh ? "RH" : "-");
  setFan(wantFan, now, !co2Valid && !rhValid);  // both sensors lost: switch off at once

  // ---- humidifier: humidity too low ----
  if (!rhValid) setHum(false, now, true);
  else if (!humOn && airHumidityPct < RH_HUM_ON_PCT)   setHum(true, now);
  else if (humOn  && airHumidityPct >= RH_HUM_OFF_PCT) setHum(false, now);

  // ---- cooling / heating: DS18B20 average (tavg), DHT22 air as backup ----
  if (TEMP_USE_DS_AVERAGE)
    controlTemperatureC = dsSensorOk ? containerTemperatureC : (dhtSensorOk ? airTemperatureC : NAN);
  else
    controlTemperatureC = dhtSensorOk ? airTemperatureC : (dsSensorOk ? containerTemperatureC : NAN);
  float T = controlTemperatureC;
  if (isnan(T)) {                                                  // no valid temperature: both OFF
    setCool(false, now, true); setHeat(false, now, true); thermWhy = "SENSOR_ERR";
  } else {
    // alerts
    bool hi = T > T_HIGH_ALERT_C;
    if (hi && !highTempAlert) Serial.printf("ALERT,HIGH_TEMP,T=%.2f\n", T);
    highTempAlert = hi;
    if (T < T_LOW_ALERT_C) { if (!lowSince) lowSince = now ? now : 1; }
    else lowSince = 0;
    bool lo = lowSince && now - lowSince >= T_LOW_ALERT_MS;
    if (lo && !lowTempAlert) Serial.printf("ALERT,LOW_TEMP,T=%.2f\n", T);
    lowTempAlert = lo;
    if (!coolOn && !heatOn) thermWhy = "OK";                       // overwritten below if a mode acts or waits
    // heating
    if (heatOn) {
      if (hi)                                        { setHeat(false, now, true); thermWhy = "HEAT_OVERTEMP"; }
      else if (T >= T_HEAT_OFF_C)                    { setHeat(false, now, true); thermWhy = "HEAT_DONE"; }
      else if (now - heatChanged >= HEAT_MAX_ON_MS)  { setHeat(false, now, true); thermWhy = "HEAT_MAX_ON"; }
    } else if (!coolOn && T < T_HEAT_ON_C && !hi) {
      setHeat(true, now); thermWhy = heatOn ? "COLD" : "COLD_WAIT";
    }
    // cooling
    if (coolOn) {
      if (T <= T_COOL_OFF_C) { setCool(false, now); thermWhy = coolOn ? "COOL_MIN_ON" : "COOL_DONE"; }
    } else if (!heatOn && T > T_COOL_ON_C) {
      setCool(true, now); thermWhy = coolOn ? "HOT" : "HOT_WAIT";
    }
  }

  // ---- pump: short pulse when the casing is dry ----
  if (!pumpOn && soilSensorOk && soilMoisturePercent < SOIL_PUMP_ON_PCT &&
      (!pumpEverRun || now - pumpLastPulse >= PUMP_LOCKOUT_MS))
    startPump(now);
}

// Manual test commands from the Serial Monitor (see header)
void ctrlSerialCommands() {
  static char buf[8]; static uint8_t len = 0;
  while (Serial.available()) {
    char c = Serial.read();
    if (c != '\n' && c != '\r') { if (len < sizeof(buf) - 1) buf[len++] = toupper(c); continue; }
    if (len == 0) continue;
    buf[len] = 0; len = 0;
    uint32_t now = millis();
    if      (!strcmp(buf, "A"))  { manualMode = false; coolDirect = false; Serial.println("MODE,AUTO"); continue; }
    if (!strcmp(buf, "C1") && heatOn)  { Serial.println("CMD,refused: heating is ON, send HT0 first"); continue; }
    if (!strcmp(buf, "HT1") && coolOn) { Serial.println("CMD,refused: cooling is ON, send C0 first"); continue; }
    manualMode = true;
    if      (!strcmp(buf, "F1")) setFan(true, now, true);
    else if (!strcmp(buf, "F0")) setFan(false, now, true);
    else if (!strcmp(buf, "H1")) setHum(true, now, true);
    else if (!strcmp(buf, "H0")) setHum(false, now, true);
    else if (!strcmp(buf, "C1")) setCool(true, now, true);
    else if (!strcmp(buf, "C0")) setCool(false, now, true);
    else if (!strcmp(buf, "HT1")) setHeat(true, now, true);
    else if (!strcmp(buf, "HT0")) setHeat(false, now, true);
    else if (!strcmp(buf, "CF1")) { coolDirect = true; setCoolFan(true); }
    else if (!strcmp(buf, "CF0")) { coolDirect = true; setCoolFan(false); }
    else if (!strcmp(buf, "CA1")) { coolDirect = true; if (!coolFanOn) { Serial.println("CMD,refused: send CF1 first"); continue; }
                                    if (tec2On) { Serial.println("CMD,refused: TEC half 2 (heating) is ON, send CB0 first"); continue; } setTec1(true); }
    else if (!strcmp(buf, "CA0")) { coolDirect = true; setTec1(false); }
    else if (!strcmp(buf, "CB1")) { coolDirect = true; if (!coolFanOn) { Serial.println("CMD,refused: send CF1 first"); continue; }
                                    if (tec1On) { Serial.println("CMD,refused: TEC half 1 (cooling) is ON, send CA0 first"); continue; } setTec2(true); }
    else if (!strcmp(buf, "CB0")) { coolDirect = true; setTec2(false); }
    else if (!strcmp(buf, "P"))  { if (!pumpOn) startPump(now); }
    else if (!strcmp(buf, "P0")) { pumpOn = false; relayWrite(RELAY_PUMP_PIN, false); }
    else if (buf[0] == 'P' && atoi(buf + 1) >= 1 && atoi(buf + 1) <= 30) {
      if (!pumpOn) startPump(now, (uint32_t)atoi(buf + 1) * 1000UL);
    }
    else { Serial.printf("CMD,unknown=%s\n", buf); continue; }
    Serial.printf("MODE,MANUAL,cmd=%s\n", buf);
  }
}
// ======================= END OF ACTUATOR CONTROL MODULE =====================

// ---------------------------------------------------------------------------
// Main program
// ---------------------------------------------------------------------------
const uint32_t SUMMARY_INTERVAL_MS = 5000;
static uint32_t lastSummary = 0;

static void printTemp(const char *key, float v) {
  if (isnan(v)) Serial.printf("%s=ERR,", key); else Serial.printf("%s=%.2f,", key, v);
}

void setup() {
  ctrlBegin();                 // relays OFF first, before anything else
  Serial.begin(115200);
  delay(500);
  Serial.println();
  Serial.println("=== FYP sensor board: heat / cool control (CH7 cool, CH6 heat) ===");
  dsBegin();
  dhtBegin();
  soilBegin();                 // soil every 60 s (soilReadIntervalMs)
  co2Begin();
  Serial.printf("DS18B20 probes found: %d (expected 2)\n", dsProbeCount);
  Serial.println("CO2 warming up for 3 min: fans ignore CO2 until then");
}

void loop() {
  dsUpdate();
  dhtUpdate();
  soilUpdate();
  co2Update();
  ctrlSerialCommands();
  ctrlUpdate();

  uint32_t now = millis();
  if (now - lastSummary < SUMMARY_INTERVAL_MS) return;
  lastSummary = now;

  Serial.print("ALL,");
  printTemp("t1", probeTemperatureC[0]);
  printTemp("t2", probeTemperatureC[1]);
  printTemp("tavg", containerTemperatureC);
  if (dhtSensorOk) Serial.printf("airT=%.1f,rh=%.1f,", airTemperatureC, airHumidityPct);
  else Serial.print("airT=ERR,rh=ERR,");
  for (uint8_t p = 0; p < SOIL_PROBES; p++) {
    if (soilProbePercent[p] < 0) Serial.printf("soil%d=ERR,", p + 1);
    else Serial.printf("soil%d=%d,", p + 1, soilProbePercent[p]);
  }
  if (soilSensorOk) Serial.printf("soil=%d,", soilMoisturePercent); else Serial.print("soil=ERR,");
  if (co2SensorOk) Serial.printf("co2=%d,", co2Ppm); else Serial.print("co2=ERR,");
  Serial.printf("co2warm=%d\n", co2WarmingUp ? 1 : 0);

  Serial.printf("CTRL,mode=%s,fan=%d,hum=%d,cool=%d,heat=%d,cfan=%d,tec1=%d,tec2=%d,pump=%d,fanWhy=%s,tmode=%s,",
                manualMode ? "MANUAL" : "AUTO", fanOn, humOn, coolOn, heatOn, coolFanOn, tec1On, tec2On, pumpOn, fanReason,
                coolOn ? "COOL" : (heatOn ? "HEAT" : "IDLE"));
  printTemp("tctl", controlTemperatureC);
  Serial.printf("why=%s\n", thermWhy);
}
