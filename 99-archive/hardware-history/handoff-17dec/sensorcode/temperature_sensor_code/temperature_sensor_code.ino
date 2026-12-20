/*
  ============================================================================
  Code of temperature sensor (2 x DS18B20)  -  FYP Mushroom Chamber, sensor controller
  ============================================================================
  Hardware : NodeMCU-32S (sensor ESP32), esp32 Arduino core 2.0.17
  Sensor   : 2 x DS18B20 waterproof probes on one 1-Wire bus
  Libraries: OneWire 2.3.8, DallasTemperature 4.0.6
  Wiring   : both probes in parallel
             RED    -> 3V3
             YELLOW -> GPIO33 (P33)
             BLACK  -> GND
             4.7 kOhm pull-up between GPIO33 and 3V3 (one resistor for both)
  Shares the board with: soil sensor (GPIO26/34) and DHT22 (GPIO27).
  Tested 10 Dec 2026: 2 of 2 probes found, 21.38 C / 18.25 C, average 19.81 C.

  HOW TO USE IN THE MAIN PROJECT
    1. Copy the "DS18B20 TEMPERATURE MODULE" block into the main program.
    2. Call dsBegin() once in setup().
    3. Call dsUpdate() in every loop() pass (non-blocking, no delay()).
    4. Use the results:
         containerTemperatureC -> average of the valid probes in C (NAN if none)
         probeTemperatureC[i]  -> each probe in C (NAN if that probe failed)
         dsProbeCount          -> probes found on the bus (expected 2)
         dsValidCount          -> probes with a valid last reading
         dsSensorOk            -> true when at least one probe is valid
  ============================================================================
*/
#include <OneWire.h>
#include <DallasTemperature.h>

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


// ---------------------------------------------------------------------------
// Stand-alone use: one line per reading, e.g.
//   DS18B20,probes=2,t1=21.38,t2=18.25,avg=19.81
// ---------------------------------------------------------------------------
void setup() {
  Serial.begin(115200);
  delay(500);
  dsBegin();
  Serial.printf("DS18B20 sensor (GPIO33) started, probes found: %d (expected %d)\n",
                dsProbeCount, DS_EXPECTED_PROBES);
}

void loop() {
  if (dsUpdate()) {
    if (dsSensorOk) {
      Serial.printf("DS18B20,probes=%d", dsValidCount);
      for (uint8_t i = 0; i < dsProbeCount; i++) {
        if (isnan(probeTemperatureC[i])) Serial.printf(",t%d=ERR", i + 1);
        else Serial.printf(",t%d=%.2f", i + 1, probeTemperatureC[i]);
      }
      Serial.printf(",avg=%.2f\n", containerTemperatureC);
    } else {
      Serial.println("DS18B20,ERROR=no valid probe (check YELLOW on GPIO33, 4.7k to 3V3, RED 3V3, BLACK GND)");
    }
  }
}
