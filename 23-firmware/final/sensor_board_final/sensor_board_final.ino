/*
  ============================================================================
  Sensor board, final  -  FYP Mushroom Chamber, sensor controller (sensor ESP32)
  ============================================================================
  Final version, 19 Dec 2026. Based on heat_cool_control_code (19 Dec), which is
  based on automatic_control_code (16 Dec). All control runs on this board.
  Readings go ONE WAY to the camera board on GPIO4 (Serial1 TX only, 9600 8N1,
  one checksummed $FYP line every 5 s); the camera board uploads them to the server.
  This board has no Wi-Fi, and nothing from the internet can switch a relay.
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
    MH-Z14A CO2 : TXD (green) -> GPIO2, RXD (blue) -> GPIO0 (was 16/17 until 20 Dec), Vin 5V, GND
    Relay board: 8-channel 5 V opto board (SRD-05VDC-SL-C), High/Low level trigger, channels 1-4, 6 and 7 used (CH5 = camera LED, camera board),
    trigger jumpers of CH1-CH4 on HIGH. DC+ = 5 V, DC- = GND.
    Relay IN1 humidifier GPIO18 | IN2 pump GPIO19 | IN3 fans (intake + exhaust) GPIO23 | IN4 cooler hot-side fans GPIO25 | IN7 TEC half 1 GPIO13 | IN6 TEC half 2 GPIO14
    All GND joined. In the chamber the relay board DC+ comes from the 5 V buck, not from the ESP32 USB.
    Link to camera board: GPIO4 (this board, TX) -> camera board GPIO32 (RX), GND joined, 3.3 V logic.

  Control limits (all in the CONTROL SETTINGS block below, easy to change)
    Fans       ON  CO2 > 1000 ppm  or RH > 95 %     OFF  CO2 < 800 ppm and RH < 90 %
    Humidifier ON  RH  < 85 %                       OFF  RH >= 90 %
    Cooling    ON  T   > 25.0 C                     OFF  T <= 22.0 C  (CH4 fans + CH7, min 3 min ON / 3 min OFF, max 60 min)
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
#include <Wire.h>
#include <esp_task_wdt.h>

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
static uint32_t dsLastTime = 0, dsLastRescan = 0;
const float     DS_MAX_SPREAD_C    = 3.0;    // probes further apart than this = warning
bool  dsMismatch = false;                    // the probes disagree
float dsMinC = NAN, dsMaxC = NAN;            // coldest / hottest valid probe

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

  if (dsState == DS_IDLE && dsProbeCount < DS_EXPECTED_PROBES && now - dsLastRescan >= DS_RESCAN_MS) {
    dsLastRescan = now; dsScan();              // look again for a lost probe
  }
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

  float sum = 0; dsValidCount = 0; dsMinC = NAN; dsMaxC = NAN;
  for (uint8_t i = 0; i < DS_MAX_PROBES; i++) probeTemperatureC[i] = NAN;
  for (uint8_t i = 0; i < dsProbeCount; i++) {
    float t = dsBus.getTempC(dsAddr[i]);
    // -127 = probe disconnected, 85 = power-on value (no real conversion)
    bool valid = (t != DEVICE_DISCONNECTED_C) && (t != 85.0f) && t > -55 && t < 125;
    probeTemperatureC[i] = valid ? t : NAN;
    if (valid) {
      sum += t; dsValidCount++;
      if (isnan(dsMinC) || t < dsMinC) dsMinC = t;
      if (isnan(dsMaxC) || t > dsMaxC) dsMaxC = t;
    }
  }
  containerTemperatureC = dsValidCount ? sum / dsValidCount : NAN;
  dsMismatch = dsValidCount > 1 && dsMaxC - dsMinC > DS_MAX_SPREAD_C;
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
const int      SOIL_FAULT_LOW_RAW  = 300;          // below this = loose wire / short (wet end is about 1300-1700)
const int      SOIL_FAULT_HIGH_RAW = 4090;         // at or above this = unplugged or out of the soil (in air = 4095)
const int      SOIL_MAX_SPREAD_PCT = 35;           // probes further apart than this are not averaged

// ---- results (read these from the rest of the program) ----
int     soilProbeRaw[SOIL_PROBES]     = {-1, -1};
int     soilProbePercent[SOIL_PROBES] = {-1, -1};
int     soilMoisturePercent = -1;
uint8_t soilValidCount      = 0;
bool    soilMismatch        = false;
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
    bool ok = soilProbeRaw[p] >= SOIL_FAULT_LOW_RAW && soilProbeRaw[p] < SOIL_FAULT_HIGH_RAW;
    soilProbePercent[p] = ok ? soilRawToPercent(p, soilProbeRaw[p]) : -1;
    if (ok) { sumPct += soilProbePercent[p]; soilValidCount++; }
  }
  digitalWrite(SOIL_PWR_PIN, LOW);                 // power off again (limits corrosion)

  soilSensorOk        = soilValidCount > 0;
  soilMoisturePercent = soilSensorOk ? (sumPct + soilValidCount / 2) / soilValidCount : -1;
  soilMismatch = soilValidCount == 2 && abs(soilProbePercent[0] - soilProbePercent[1]) > SOIL_MAX_SPREAD_PCT;
  if (soilMismatch) {                              // one probe is probably wrong: trust the wetter one (no flooding)
    soilMoisturePercent = max(soilProbePercent[0], soilProbePercent[1]);
    Serial.printf("ALERT,SOIL_MISMATCH,soil1=%d,soil2=%d\n", soilProbePercent[0], soilProbePercent[1]);
  } else if (soilValidCount == 1) Serial.println("ALERT,SOIL_ONE_PROBE");
  else if (soilValidCount == 0)   Serial.println("ALERT,SOIL_NO_PROBE");

  soilLastRead  = now;
  soilFirstRead = false;
  soilState     = SOIL_IDLE;
  return true;
}
// ===================== END OF SOIL MOISTURE SENSOR MODULE ===================

// ======================== MH-Z14A CO2 MODULE ================================
// ---- configuration ----
const int      CO2_RX_PIN          = 2;       // ESP32 RX2  <- sensor TXD (green) (moved from 16 on 20 Dec)
const int      CO2_TX_PIN          = 0;       // ESP32 TX2  -> sensor RXD (blue) (moved from 17 on 20 Dec)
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
const uint8_t RELAY_FANS_PIN       = 23;     // CH3: chamber fans (12 V)
const uint8_t RELAY_PUMP_PIN       = 19;     // CH2: water pump (5 V)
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
const float    T_COOL_OFF_C         = 22.0;   // cooling OFF at/below this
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
const uint32_t COOL_MAX_ON_MS       = 3600000; // cooling at most 60 min in one go
const uint32_t COOL_REST_MS         = 300000;  // then at least 5 min OFF
const uint32_t HUM_MAX_ON_MS        = 900000;  // humidifier at most 15 min in one go
const uint32_t HUM_REST_MS          = 300000;  // then at least 5 min OFF
const uint32_t CO2_FAIL_PERIOD_MS   = 600000;  // CO2 sensor failed: fans run CO2_FAIL_RUN_MS every period
const uint32_t CO2_FAIL_RUN_MS      = 30000;
const uint8_t  PUMP_MAX_PER_DAY     = 12;      // automatic pulses per 24 h
const uint8_t  PUMP_MAX_NO_RISE     = 3;       // pulses without the soil getting wetter, then stop
const int      SOIL_RISE_PCT        = 3;
const bool     FLOAT_INTERLOCK      = false;  // water level is not shown on the screen; it does not stop the pump or humidifier
const uint8_t  FLOAT_PIN            = 36;      // 3V3 -> float -> GPIO36 -> 560 Ohm -> GND
const int      FLOAT_THRESHOLD_RAW  = 2000;    // above = switch closed
const bool     FLOAT_CLOSED_MEANS_OK = true;   // float mounted normally open: broken wire reads LOW
const uint8_t  FLOAT_DEBOUNCE       = 3;       // same result this many checks (1 s each)
bool waterOk = false;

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
static uint32_t humRestSince = 0, coolRestSince = 0, pumpDayStart = 0;
static bool     humResting = false, coolResting = false, pumpBlocked = false;
static bool     co2Latch = false, rhLatch = false;
static uint8_t  pumpToday = 0, pumpNoRise = 0, floatCount = 0;
static int      soilAtPulse = -1;

static void floatUpdate() {                        // debounced float switch
  bool ok = (analogRead(FLOAT_PIN) > FLOAT_THRESHOLD_RAW) == FLOAT_CLOSED_MEANS_OK;
  if (ok == waterOk) { floatCount = 0; return; }
  if (++floatCount < FLOAT_DEBOUNCE) return;
  waterOk = ok; floatCount = 0;
  Serial.println(ok ? "WATER,OK" : "ALERT,WATER_LOW");
}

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
  coolChanged = now;                               // Peltier rests 3 min after any reset
  heatChanged = now;
  pumpEverRun = true; pumpLastPulse = now;         // first automatic pulse 10 min after boot
  pumpDayStart = now;
  analogSetPinAttenuation(FLOAT_PIN, ADC_11db);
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

  floatUpdate();
  bool water = waterOk || !FLOAT_INTERLOCK;

  // ---- fans: CO2 too high OR humidity too high ----
  bool co2Valid = co2SensorOk && !co2WarmingUp;
  bool rhValid  = dhtSensorOk;
  co2Latch = co2Valid && (co2Latch ? co2Ppm >= CO2_FAN_OFF_PPM : co2Ppm > CO2_FAN_ON_PPM);
  rhLatch  = rhValid  && (rhLatch  ? airHumidityPct >= RH_FAN_OFF_PCT : airHumidityPct > RH_FAN_ON_PCT);
  bool co2Timed = !co2SensorOk && !co2WarmingUp && now % CO2_FAIL_PERIOD_MS < CO2_FAIL_RUN_MS;
  bool wantFan  = co2Latch || rhLatch || co2Timed;
  fanReason = co2Latch ? (rhLatch ? "CO2+RH" : "CO2") : (rhLatch ? "RH" : (co2Timed ? "CO2_FAIL" : "-"));
  setFan(wantFan, now, !co2Valid && !rhValid);

  // ---- humidifier: humidity too low, with water, limited run time ----
  if (humResting && now - humRestSince >= HUM_REST_MS) humResting = false;
  if (!rhValid || !water) setHum(false, now, true);
  else if (humOn && now - humChanged >= HUM_MAX_ON_MS) {
    setHum(false, now, true); humResting = true; humRestSince = now; Serial.println("ALERT,HUM_MAX_ON");
  }
  else if (!humOn && !humResting && airHumidityPct < RH_HUM_ON_PCT) setHum(true, now);
  else if (humOn && airHumidityPct >= RH_HUM_OFF_PCT) setHum(false, now);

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
    // two probes that disagree: use the one closer to the DHT22 air reading
    if (dsMismatch && dhtSensorOk && TEMP_USE_DS_AVERAGE) {
      T = fabs(dsMinC - airTemperatureC) < fabs(dsMaxC - airTemperatureC) ? dsMinC : dsMaxC;
      controlTemperatureC = T;
    }
    static bool mismatchSaid = false;
    if (dsMismatch && !mismatchSaid) Serial.printf("ALERT,TEMP_MISMATCH,min=%.2f,max=%.2f\n", dsMinC, dsMaxC);
    mismatchSaid = dsMismatch;
    // over-temperature looks at the hottest reading of any sensor
    float hottest = T;
    if (dsSensorOk && dsMaxC > hottest) hottest = dsMaxC;
    if (dhtSensorOk && airTemperatureC > hottest) hottest = airTemperatureC;
    bool hi = hottest > T_HIGH_ALERT_C;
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
    if (coolResting && now - coolRestSince >= COOL_REST_MS) coolResting = false;
    if (coolOn) {
      if (T <= T_COOL_OFF_C) { setCool(false, now); thermWhy = coolOn ? "COOL_MIN_ON" : "COOL_DONE"; }
      else if (now - coolChanged >= COOL_MAX_ON_MS) {
        setCool(false, now, true); coolResting = true; coolRestSince = now; thermWhy = "COOL_MAX_ON";
      }
    } else if (!heatOn && !coolResting && T > T_COOL_ON_C) {
      setCool(true, now); thermWhy = coolOn ? "HOT" : "HOT_WAIT";
    }
  }

  // ---- pump: short pulse when the casing is dry, with water and limits ----
  if (now - pumpDayStart >= 86400000UL) { pumpDayStart = now; pumpToday = 0; }
  if (pumpBlocked && soilSensorOk && soilMoisturePercent >= soilAtPulse + SOIL_RISE_PCT) {
    pumpBlocked = false; pumpNoRise = 0;
  }
  if (!pumpOn && !pumpBlocked && water && pumpToday < PUMP_MAX_PER_DAY &&
      soilSensorOk && soilMoisturePercent < SOIL_PUMP_ON_PCT && now - pumpLastPulse >= PUMP_LOCKOUT_MS) {
    pumpNoRise = (soilAtPulse >= 0 && soilMoisturePercent < soilAtPulse + SOIL_RISE_PCT) ? pumpNoRise + 1 : 0;
    if (pumpNoRise >= PUMP_MAX_NO_RISE) { pumpBlocked = true; Serial.println("ALERT,PUMP_BLOCKED,soil not rising"); }
    else {
      soilAtPulse = soilMoisturePercent;
      startPump(now);
      if (++pumpToday == PUMP_MAX_PER_DAY) Serial.println("ALERT,PUMP_DAILY_LIMIT");
    }
  }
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
    if      (!strcmp(buf, "A"))  { manualMode = false; if (coolDirect) coolSeqStart = millis(); coolDirect = false; Serial.println("MODE,AUTO"); continue; }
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

// ================= LCD 16x2, I2C backpack (SDA 21, SCL 22), display only =================
const uint8_t  LCD_ADDR     = 0x27;
const uint32_t LCD_PAGE_MS  = 15000;            // next screen every 15 s
static bool lcdReady = false;

static bool lcdWrite(uint8_t v) {              // 0x08 keeps the backlight on
  Wire.beginTransmission(LCD_ADDR); Wire.write(v | 0x08); return Wire.endTransmission() == 0;
}
static void lcdNibble(uint8_t v) { lcdWrite(v | 0x04); lcdWrite(v); delayMicroseconds(50); }
static void lcdSend(uint8_t v, uint8_t rs) { lcdNibble((v & 0xF0) | rs); lcdNibble((v << 4) | rs); }
static void lcdCmd(uint8_t c) { lcdSend(c, 0); if (c < 4) delay(2); }
static void lcdLine(uint8_t row, const char *t) {
  lcdCmd(row ? 0xC0 : 0x80);
  for (uint8_t i = 0; i < 16; i++) lcdSend(*t ? *t++ : ' ', 1);
}
static void lcdInit() {
  for (uint8_t i = 0; i < 3; i++) { lcdNibble(0x30); delay(5); }
  lcdNibble(0x20); lcdCmd(0x28); lcdCmd(0x0C); lcdCmd(0x06); lcdCmd(0x01);
}
static void num(char *out, size_t n, bool ok, float v, uint8_t dec) {
  if (ok && !isnan(v)) snprintf(out, n, "%.*f", dec, v); else snprintf(out, n, "--");
}

void lcdBegin() { Wire.begin(21, 22); Wire.setTimeOut(20); }   // short timeout: a bad LCD wire must not stall control

void lcdUpdate(uint32_t now) {
  static uint32_t last = 0; static uint8_t page = 0;
  if (now - last < LCD_PAGE_MS) return;
  last = now;
  if (!lcdWrite(0)) { lcdReady = false; return; }              // not connected: try again later
  if (!lcdReady) { lcdInit(); lcdReady = true; }

  char a[24], b[24], x[10], y[10];
  switch (page) {
    case 0:
      num(x, sizeof x, dhtSensorOk, airTemperatureC, 1); num(y, sizeof y, dhtSensorOk, airHumidityPct, 0);
      snprintf(a, sizeof a, "Air %sC RH %s%%", x, y);
      num(x, sizeof x, dsSensorOk, containerTemperatureC, 1);
      snprintf(b, sizeof b, "Probes %sC", x);
      break;
    case 1:
      num(x, sizeof x, co2SensorOk && !co2WarmingUp, co2Ppm, 0);
      snprintf(a, sizeof a, "CO2 %s ppm", co2WarmingUp ? "warming" : x);
      num(x, sizeof x, soilSensorOk, soilMoisturePercent, 0);
      snprintf(b, sizeof b, "Soil %s%%", x);
      break;
    case 2:
      snprintf(a, sizeof a, "%s Fan:%d Hum:%d", manualMode ? "MAN" : "AUT", fanOn, humOn);
      snprintf(b, sizeof b, "Cl:%d Ht:%d Pump:%d", coolOn, heatOn, pumpOn);
      break;
    default: {
      const char *w = "No alerts";
      if (!dhtSensorOk) w = "Air sensor fault";
      else if (!dsSensorOk) w = "Probe fault";
      else if (dsMismatch) w = "Probes disagree";
      else if (!soilSensorOk) w = "Soil fault";
      else if (soilMismatch) w = "Soil disagrees";
      else if (!co2SensorOk && !co2WarmingUp) w = "CO2 fault";
      else if (pumpBlocked) w = "Pump blocked";
      else if (!isnan(controlTemperatureC) && controlTemperatureC > T_HIGH_ALERT_C) w = "Too hot!";
      snprintf(a, sizeof a, "Status:"); snprintf(b, sizeof b, "%s", w);
    }
  }
  lcdLine(0, a); lcdLine(1, b);
  page = (page + 1) % 4;
}

// ---------- readings to the camera board (Chamber app), one way, GPIO4 ----------
const int LINK_TX_PIN = 4;
const uint32_t LINK_BAUD = 9600;
#include <esp_timer.h>

// Name of the reason for the last reset (copied from fyp_iot_client.ino), fixed at boot.
static const char *resetName() {
  switch (esp_reset_reason()) {
    case ESP_RST_POWERON: return "POWERON";
    case ESP_RST_EXT: return "EXT";
    case ESP_RST_SW: return "SW";
    case ESP_RST_PANIC: return "PANIC";
    case ESP_RST_INT_WDT: return "INT_WDT";
    case ESP_RST_TASK_WDT: return "TASK_WDT";
    case ESP_RST_WDT: return "WDT";
    case ESP_RST_BROWNOUT: return "BROWNOUT";
    default: return "UNKNOWN";
  }
}

// $FYP,seq,up,t1,t2,tavg,airT,rh,soil1,soil2,soil,co2,warm,flags,why,rst*XX
static void linkSend() {
  static uint32_t seq = 0, last = 0;
  static const char *rst = resetName();               // reset reason, fixed at boot
  if (millis() - last < 5000) return;
  last = millis();
  char f[9][10];
  for (int i = 0; i < 9; i++) f[i][0] = 0;            // empty = no reading
  if (dsProbeCount > 0 && !isnan(probeTemperatureC[0])) snprintf(f[0], 10, "%.2f", probeTemperatureC[0]);
  if (dsProbeCount > 1 && !isnan(probeTemperatureC[1])) snprintf(f[1], 10, "%.2f", probeTemperatureC[1]);
  if (!isnan(containerTemperatureC)) snprintf(f[2], 10, "%.2f", containerTemperatureC);
  if (dhtSensorOk) { snprintf(f[3], 10, "%.1f", airTemperatureC); snprintf(f[4], 10, "%.1f", airHumidityPct); }
  if (soilProbePercent[0] >= 0) snprintf(f[5], 10, "%d", soilProbePercent[0]);
  if (soilProbePercent[1] >= 0) snprintf(f[6], 10, "%d", soilProbePercent[1]);
  if (soilSensorOk) snprintf(f[7], 10, "%d", soilMoisturePercent);
  if (co2SensorOk) snprintf(f[8], 10, "%d", co2Ppm);
  // Bit 128 "water OK" is sent as waterOk || !FLOAT_INTERLOCK: the water level does not stop any output.
  // off in this code, so the bit must not raise a false WATER_LOW in the app.
  bool water = waterOk || !FLOAT_INTERLOCK;
  unsigned flags = (manualMode ? 1 : 0) | (fanOn ? 2 : 0) | (humOn ? 4 : 0) | (coolOn ? 8 : 0) |
                   (heatOn ? 16 : 0) | (pumpOn ? 32 : 0) | (pumpBlocked ? 64 : 0) | (water ? 128 : 0);
  uint32_t up = (uint32_t)(esp_timer_get_time() / 1000000);  // seconds, no 49-day wrap
  char line[160];
  snprintf(line, sizeof(line), "$FYP,%u,%u,%s,%s,%s,%s,%s,%s,%s,%s,%s,%d,%u,%s,%s",
           (unsigned)++seq, (unsigned)up, f[0], f[1], f[2], f[3], f[4], f[5], f[6], f[7], f[8],
           co2WarmingUp ? 1 : 0, flags, strlen(fanReason) < 7 ? fanReason : "-", rst);
  uint8_t sum = 0;
  for (const char* p = line + 1; *p; p++) sum ^= (uint8_t)*p;
  Serial1.printf("%s*%02X\n", line, sum);
}

void setup() {
  ctrlBegin();                 // relays OFF first, before anything else
  Serial.begin(115200);
  delay(500);
  Serial.println();
  Serial.println("=== FYP sensor board, final: control + one-way link to camera board (GPIO4) ===");
  dsBegin();
  dhtBegin();
  soilBegin();                 // soil every 60 s (soilReadIntervalMs)
  co2Begin();
  lcdBegin();
  Serial1.setTxBufferSize(256);  // a full $FYP line never blocks the control loop
  Serial1.begin(LINK_BAUD, SERIAL_8N1, -1, LINK_TX_PIN);
  Serial.printf("RESET_REASON,%d\n", (int)esp_reset_reason());
  esp_task_wdt_init(10, true);  // a hung loop restarts the board (relays go OFF)
  enableLoopWDT();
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
  lcdUpdate(millis());
  linkSend();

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
