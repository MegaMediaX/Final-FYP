/*
  ============================================================================
  Code of soil moisture sensor (2 probes, average)  -  FYP Mushroom Chamber
  ============================================================================
  Hardware : NodeMCU-32S (sensor ESP32), esp32 Arduino core 2.0.17
  Sensors  : 2 x resistive fork probe + LM393 module
  Wiring   : both modules VCC -> GPIO26 (switched power, ON only while reading)
             both modules GND -> GND
             probe 1 AO       -> GPIO34 (ADC1)
             probe 2 AO       -> GPIO35 (ADC1)   (ADC1 keeps working with Wi-Fi on)
             DO pins          -> not connected
  Calibration (cup-of-water test):
             probe 1 (10 Dec 2026): dry (air) = 4095 raw -> 0 %, wet (water) = 1331 raw -> 100 %
             probe 2 (10 Dec 2026): dry (air) = 4095 raw -> 0 %, wet (water) = 1734 raw -> 100 %
             Re-calibrate both in the real casing/compost before final use.

  HOW TO USE IN THE MAIN PROJECT
    1. Copy the "SOIL MOISTURE SENSOR MODULE" block below into the main program.
    2. Call soilBegin() once in setup().
    3. Call soilUpdate() in every loop() pass. It is non-blocking (no delay()).
    4. Use the results anywhere:
         soilMoisturePercent     -> average of the valid probes, 0..100 % (-1 if none valid)
         soilProbePercent[0..1]  -> each probe in % (-1 if that probe is faulty)
         soilProbeRaw[0..1]      -> each probe's averaged ADC value (0..4095)
         soilValidCount          -> number of valid probes (0, 1 or 2)
         soilSensorOk            -> true when at least one probe is valid
  ============================================================================
*/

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


// ---------------------------------------------------------------------------
// Stand-alone use: prints one line per reading, e.g.
//   SOIL,raw1=2210,raw2=2350,m1=68,m2=63,moisture=66
// ---------------------------------------------------------------------------
void setup() {
  Serial.begin(115200);
  soilBegin();
  soilReadIntervalMs = 2000;    // fast readings for bench tests only (project: 60000)
}

void loop() {
  if (soilUpdate()) {
    Serial.printf("SOIL,raw1=%d,raw2=%d,m1=%d,m2=%d,", soilProbeRaw[0], soilProbeRaw[1],
                  soilProbePercent[0], soilProbePercent[1]);
    if (soilSensorOk) Serial.printf("moisture=%d\n", soilMoisturePercent);
    else Serial.println("ERROR=both probes faulty (check AO wires GPIO34/35 and VCC on GPIO26)");
  }
  // other sensors and control tasks run here without being blocked
}
