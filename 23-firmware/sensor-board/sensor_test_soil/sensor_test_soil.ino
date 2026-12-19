/*
  sensor_test_soil.ino  -  test for the soil moisture probe + LM393 module
  Board: NodeMCU-32S (the SENSOR ESP32, same one as the DS18B20 probes), esp32 core 2.0.17
  No extra library needed.

  Wiring:
    Probe (fork) 2 pins  -> module 2-pin side (+ and -), any way round
    Module VCC -> GPIO26 (P26)   (the ESP32 powers the module only while reading,
                                  so the probe does not corrode)
    Module GND -> GND
    Module AO  -> GPIO34 (P34)   (analog value)
    Module DO  -> not connected
  The DS18B20 probes stay as they are (GPIO33, 3V3, GND, 4.7k).

  Serial Monitor: 115200 baud.

  Calibration (do once, then edit the two numbers below):
    1. Probe dry in the air      -> note "raw" -> put it in SOIL_DRY_RAW
    2. Probe in a glass of water -> note "raw" -> put it in SOIL_WET_RAW
*/

#define SOIL_PWR_PIN 26
#define SOIL_AO_PIN  34

int SOIL_DRY_RAW = 4095;   // raw value with the probe in dry air   (edit after calibration)
int SOIL_WET_RAW = 1500;   // raw value with the probe in water     (edit after calibration)

int readSoilRaw() {
  digitalWrite(SOIL_PWR_PIN, HIGH);      // power the module
  delay(150);                            // let the reading settle
  long sum = 0;
  for (int i = 0; i < 10; i++) { sum += analogRead(SOIL_AO_PIN); delay(5); }
  digitalWrite(SOIL_PWR_PIN, LOW);       // power off again
  return sum / 10;
}

int soilPercent(int raw) {
  long pct = (long)(SOIL_DRY_RAW - raw) * 100 / (SOIL_DRY_RAW - SOIL_WET_RAW);
  return constrain(pct, 0, 100);
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  pinMode(SOIL_PWR_PIN, OUTPUT);
  digitalWrite(SOIL_PWR_PIN, LOW);
  analogReadResolution(12);                          // 0..4095
  analogSetPinAttenuation(SOIL_AO_PIN, ADC_11db);    // full 0..3.3 V range
  Serial.println("\n=== Soil moisture test (LM393 module, AO on GPIO34, VCC from GPIO26) ===");
  Serial.println("Probe in air = dry (high raw). Probe in water = wet (low raw).");
}

void loop() {
  int raw = readSoilRaw();
  float volts = raw * 3.3 / 4095.0;
  Serial.printf("Soil raw: %4d  (%.2f V)  ->  moisture: %3d %%", raw, volts, soilPercent(raw));
  if (raw < 50) Serial.print("   WARNING: ~0 V, check AO wire / module power");
  else if (raw > 4090) Serial.print("   (fully dry or probe not touching anything)");
  Serial.println();
  delay(2000);
}
