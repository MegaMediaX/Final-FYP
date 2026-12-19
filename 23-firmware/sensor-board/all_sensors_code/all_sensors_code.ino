/*
  ============================================================================
  Code of all sensors (sensor board test)  -  FYP Mushroom Chamber, sensor controller
  ============================================================================
  Hardware : NodeMCU-32S (sensor ESP32), esp32 Arduino core 2.0.17
  Libraries: OneWire 2.3.8, DallasTemperature 4.0.6, Adafruit DHT sensor library
  Purpose  : read ALL tested sensors together on one board, so they can be checked at the same time.
             The four modules below are copied unchanged from the tested single-sensor codes:
               temperature_sensor_code, humidity_sensor_code, soil_moisture_sensor_code, co2_sensor_code

  Pin map (sensor ESP32)
    DS18B20 x2  : DATA GPIO33 (4.7 kOhm pull-up to 3V3), VCC 3V3
    DHT22       : DATA GPIO27, VCC 3V3
    Soil probe 1: AO GPIO34   | Soil probe 2: AO GPIO35   | both module VCC from GPIO26 (switched)
    MH-Z14A CO2 : TXD (green) -> GPIO16, RXD (blue) -> GPIO17, Vin 5V/VIN, GND
    All GND joined.

  Serial Monitor 115200 baud. Every 5 s one summary line, e.g.
    ALL,t1=21.38,t2=18.25,tavg=19.81,airT=20.3,rh=58.1,soil1=0,soil2=0,soil=0,co2=970,co2warm=0
  A value of ERR means that sensor has no valid reading (check its wiring).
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
const int      SOIL_FAULT_RAW      = 300;          // below this = loose wire / short
const int      SOIL_FAULT_HIGH_RAW = 4090;         // at or above = unplugged or in air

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
    bool ok = soilProbeRaw[p] >= SOIL_FAULT_RAW && soilProbeRaw[p] < SOIL_FAULT_HIGH_RAW;
    soilProbePercent[p] = ok ? soilRawToPercent(p, soilProbeRaw[p]) : -1;
    if (ok) { sumPct += soilProbePercent[p]; soilValidCount++; }
  }
  digitalWrite(SOIL_PWR_PIN, LOW);                 // power off again (limits corrosion)

  soilSensorOk        = soilValidCount > 0;
  soilMoisturePercent = soilSensorOk ? (sumPct + soilValidCount / 2) / soilValidCount : -1;
  if (soilValidCount == 2 && abs(soilProbePercent[0] - soilProbePercent[1]) > 35)   // do not average a bad probe
    soilMoisturePercent = max(soilProbePercent[0], soilProbePercent[1]);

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

// ---------------------------------------------------------------------------
// Combined test: every sensor runs non-blocking; one summary line every 5 s
// ---------------------------------------------------------------------------
const uint32_t SUMMARY_INTERVAL_MS = 5000;
static uint32_t lastSummary = 0;

static void printTemp(const char *key, float v) {
  if (isnan(v)) Serial.printf("%s=ERR,", key); else Serial.printf("%s=%.2f,", key, v);
}

void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println();
  Serial.println("=== FYP sensor board: all sensors test ===");
  dsBegin();
  dhtBegin();
  soilBegin();
  soilReadIntervalMs = 5000;   // bench test: soil every 5 s (project: 60 s)
  co2Begin();
  Serial.printf("DS18B20 probes found: %d (expected 2)\n", dsProbeCount);
  Serial.println("CO2 sensor warming up for 3 min (co2warm=1)");
}

void loop() {
  dsUpdate();
  dhtUpdate();
  soilUpdate();
  co2Update();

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
}
