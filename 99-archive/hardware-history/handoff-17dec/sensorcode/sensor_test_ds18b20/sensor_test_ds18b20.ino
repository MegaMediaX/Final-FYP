/*
  sensor_test_ds18b20.ino  -  test for the 2 waterproof DS18B20 probes
  Board: NodeMCU-32S (the SENSOR ESP32, not the camera one), esp32 core 2.0.17
  Libraries: OneWire, DallasTemperature (already used by the earlier wiring test)

  Wiring (both probes in parallel on one bus):
    RED    -> 3V3
    BLACK  -> GND
    YELLOW -> GPIO33 (P33)
    4.7 kOhm resistor between GPIO33 and 3V3  (only ONE resistor for both probes)

  Serial Monitor: 115200 baud.
*/
#include <OneWire.h>
#include <DallasTemperature.h>

#define ONE_WIRE_PIN 33

OneWire oneWire(ONE_WIRE_PIN);
DallasTemperature sensors(&oneWire);
DeviceAddress addr[4];
int found = 0;

void printAddr(DeviceAddress a) {
  for (int i = 0; i < 8; i++) { if (a[i] < 16) Serial.print("0"); Serial.print(a[i], HEX); }
}

void scan() {
  sensors.begin();
  found = 0;
  int n = sensors.getDeviceCount();
  for (int i = 0; i < n && i < 4; i++) if (sensors.getAddress(addr[i], i)) found++;
  Serial.printf("\nProbes found on GPIO%d: %d (expected 2)\n", ONE_WIRE_PIN, found);
  for (int i = 0; i < found; i++) { Serial.printf("  Probe %d address: ", i + 1); printAddr(addr[i]); Serial.println(); }
  if (found == 0) {
    pinMode(ONE_WIRE_PIN, INPUT);
    int level = digitalRead(ONE_WIRE_PIN);
    Serial.println("  FAIL: no probe answers.");
    if (level == LOW) Serial.println("  Data line is LOW: yellow may touch GND, or red/black swapped.");
    else Serial.println("  Data line is HIGH: check yellow wire is on GPIO33 and red on 3V3, black on GND.");
    Serial.println("  Also check the 4.7k resistor is between GPIO33 and 3V3.");
  } else if (found == 1) {
    Serial.println("  Only 1 probe: check the second probe's 3 wires.");
  } else {
    Serial.println("  PASS: both probes detected.");
  }
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  Serial.println("\n=== DS18B20 waterproof probe test ===");
  sensors.setResolution(12);
  scan();
}

void loop() {
  if (found == 0) { delay(3000); scan(); return; }
  sensors.requestTemperatures();
  float sum = 0; int good = 0;
  for (int i = 0; i < found; i++) {
    float t = sensors.getTempC(addr[i]);
    Serial.printf("Probe %d: ", i + 1);
    if (t == DEVICE_DISCONNECTED_C) Serial.println("ERROR -127 (wire disconnected)");
    else if (t == 85.0) Serial.println("85.00 C (power-on value: check red wire / 3V3)");
    else { Serial.printf("%.2f C\n", t); sum += t; good++; }
  }
  // Container temperature = average of the probes that gave a valid reading
  if (good > 0) Serial.printf(">> Container temperature (average of %d probe%s): %.2f C\n", good, good > 1 ? "s" : "", sum / good);
  else Serial.println(">> Container temperature: no valid probe reading");
  Serial.println("---- hold a probe in your hand: its value should rise ----");
  delay(2000);
}
