/*
  ============================================================================
  Water level sensor calibration  -  FYP Mushroom Chamber, sensor controller
  ============================================================================
  Hardware : NodeMCU-32S (sensor ESP32), esp32 Arduino core 2.0.17
  Sensor   : resistive float level sensor, 2 yellow wires (about 100 Ohm with
             the float at the bottom, about 150 Ohm at the top; to be confirmed)
  Purpose  : READ-ONLY calibration. Prints the averaged ADC value, the voltage
             and the float resistance every 0.5 s. Switches NO relay: all six
             relay inputs (GPIO18, 19, 23, 25, 13, 14) are held LOW (OFF).
             Written 17 Dec 2026. NOT yet compiled or uploaded.

  Wiring (voltage divider):
    3V3 -> yellow wire 1 -> float sensor -> yellow wire 2 -> GPIO36
    GPIO36 -> 560 Ohm resistor -> GND
    (100 nF from GPIO36 to GND recommended later; the code averages 32 samples)
  Expected: V = 3.3 * 560 / (560 + Rfloat)
    float 100 Ohm -> about 2.80 V (ADC about 3400-3500)
    float 150 Ohm -> about 2.60 V (ADC about 3150-3250)
  Float wire open    -> GPIO36 pulled to 0 V  -> "OPEN"
  Float wire shorted -> GPIO36 at 3.3 V       -> "SHORT"

  Procedure: open the Serial Monitor at 115200 baud. Hold the float at the
  bottom (empty) for 20 s, then at the top (full) for 20 s, then at a few
  heights in between. Copy the lines; the empty / full values set the
  low-water threshold in the interlock code.

  Output every 0.5 s:
    LVL,raw=3421,mv=2795,rFloat=101,min=3410,max=3430,state=OK
  ============================================================================
*/

const uint8_t  LVL_PIN          = 36;      // input only, no internal pull-up
const float    LVL_R_FIXED_OHM  = 560.0;   // resistor GPIO36 -> GND
const float    LVL_SUPPLY_MV    = 3300.0;  // measure the 3V3 pin and correct here
const uint8_t  LVL_SAMPLES      = 32;      // averaged per reading (no cap fitted yet)
const uint32_t LVL_PRINT_MS     = 500;     // one line every 0.5 s
const uint32_t LVL_WINDOW_MS    = 10000;   // min / max over the last 10 s
const int      LVL_OPEN_RAW     = 100;     // below this: float wire open
const int      LVL_SHORT_RAW    = 4050;    // above this: float shorted / resistor missing

const uint8_t  RELAY_PINS[]     = {18, 19, 23, 25, 13, 14};   // CH1-CH6, held OFF

static uint32_t lastPrint = 0, windowStart = 0;
static int      winMin = 4095, winMax = 0;

void setup() {
  for (uint8_t i = 0; i < sizeof(RELAY_PINS); i++) {   // relays OFF first, before anything else
    digitalWrite(RELAY_PINS[i], LOW);
    pinMode(RELAY_PINS[i], OUTPUT);
    digitalWrite(RELAY_PINS[i], LOW);
  }
  Serial.begin(115200);
  delay(500);
  analogReadResolution(12);                            // 0..4095
  analogSetPinAttenuation(LVL_PIN, ADC_11db);          // 0..3.3 V input range
  Serial.println();
  Serial.println("=== FYP sensor board: water level calibration (read-only, all relays OFF) ===");
  Serial.println("Float at the bottom 20 s, then at the top 20 s, then in between.");
  windowStart = millis();
}

void loop() {
  uint32_t now = millis();
  if (now - lastPrint < LVL_PRINT_MS) return;
  lastPrint = now;

  long sumRaw = 0, sumMv = 0;
  for (uint8_t i = 0; i < LVL_SAMPLES; i++) {
    sumRaw += analogRead(LVL_PIN);
    sumMv  += analogReadMilliVolts(LVL_PIN);           // uses the chip's ADC calibration
  }
  int raw = sumRaw / LVL_SAMPLES;
  int mv  = sumMv / LVL_SAMPLES;

  if (now - windowStart >= LVL_WINDOW_MS) { windowStart = now; winMin = 4095; winMax = 0; }
  if (raw < winMin) winMin = raw;
  if (raw > winMax) winMax = raw;

  const char *state = raw < LVL_OPEN_RAW ? "OPEN" : (raw > LVL_SHORT_RAW ? "SHORT" : "OK");
  Serial.printf("LVL,raw=%d,mv=%d,", raw, mv);
  if (mv > 50 && mv < LVL_SUPPLY_MV - 20)              // R = Rfixed * (Vs - V) / V
    Serial.printf("rFloat=%.0f,", LVL_R_FIXED_OHM * (LVL_SUPPLY_MV - mv) / mv);
  else
    Serial.print("rFloat=ERR,");
  Serial.printf("min=%d,max=%d,state=%s\n", winMin, winMax, state);
}
