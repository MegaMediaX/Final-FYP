// Claude_Wiring_Test_Sensor_ESP32.ino
// Wiring test for the SENSOR ESP32 (NodeMCU-32S), from the FYP record of 4 Dec 2026.
//
// Checks (one PASS/FAIL line each on Serial, 115200 baud):
//   1. DHT11 #1  DATA = GPIO27 (P27)
//   2. DHT11 #2  DATA = GPIO32 (P32)
//   3. DS18B20 bus DATA = GPIO33 (P33), 4.7k pull-up to 3V3, expects EXPECTED_DS18B20 probes
//   4. Soil-moisture AO = GPIO34 (P34), analog read, checks it is not stuck at a rail
//   5. MH-Z14A PWM = GPIO36 (P36), measures the PWM cycle and converts it to ppm
//
// No UART link test here: the record says the sensor-to-camera link is not finalized.
//
// Libraries (Arduino Library Manager):
//   "DHT sensor library" by Adafruit (also installs Adafruit Unified Sensor if asked)
//   "OneWire" by Paul Stoffregen
//   "DallasTemperature" by Miles Burton
// Board: NodeMCU-32S (esp32:esp32:nodemcu-32s) or ESP32 Dev Module.

#include <DHT.h>
#include <OneWire.h>
#include <DallasTemperature.h>

const int PIN_DHT1     = 27;
const int PIN_DHT2     = 32;
const int PIN_DS18B20  = 33;
const int PIN_SOIL_AO  = 34;
const int PIN_CO2_PWM  = 36;   // input-only pin, fine for pulseIn

const int EXPECTED_DS18B20 = 2;  // set to 1 if only one probe is wired

DHT dht1(PIN_DHT1, DHT11);
DHT dht2(PIN_DHT2, DHT11);
OneWire oneWire(PIN_DS18B20);
DallasTemperature ds(&oneWire);

int passCount = 0;
int failCount = 0;

void report(const char* name, bool ok, const String& detail) {
  if (ok) passCount++; else failCount++;
  Serial.printf("%s  %s - %s\n", ok ? "PASS" : "FAIL", name, detail.c_str());
}

// ---------- 1 and 2: DHT11 ----------
bool testDHT(DHT& d, const char* name, int pin) {
  float h = NAN, t = NAN;
  for (int i = 0; i < 5; i++) {        // DHT11 needs about 2 s between reads
    delay(2000);
    h = d.readHumidity();
    t = d.readTemperature();
    if (!isnan(h) && !isnan(t)) break;
  }
  if (isnan(h) || isnan(t)) {
    report(name, false, "no reading on GPIO" + String(pin) +
           " (check 3V3, DATA and GND, and the module's own pin order)");
    return false;
  }
  bool ok = (t > -5 && t < 60) && (h >= 5 && h <= 100);
  report(name, ok, "T=" + String(t, 1) + " C, RH=" + String(h, 1) + " %");
  return ok;
}

// ---------- 3: DS18B20 bus ----------
String addrToHex(const DeviceAddress& a) {
  String s;
  for (uint8_t i = 0; i < 8; i++) {
    char b[3];
    sprintf(b, "%02X", a[i]);
    s += b;
  }
  return s;
}

void testDS18B20() {
  ds.begin();
  int n = ds.getDeviceCount();
  bool countOk = (n == EXPECTED_DS18B20);
  report("DS18B20 device count", countOk,
         "found " + String(n) + ", expected " + String(EXPECTED_DS18B20) +
         (n == 0 ? " (check 4.7k pull-up between 3V3 and DATA, and wiring)" : ""));

  if (n == 0) return;

  ds.requestTemperatures();
  delay(800);  // 12-bit conversion takes up to 750 ms
  for (int i = 0; i < n; i++) {
    DeviceAddress addr;
    ds.getAddress(addr, i);
    float t = ds.getTempCByIndex(i);
    bool ok = (t > -55 && t < 125 && t != 85.0f && t != -127.0f);
    report(("DS18B20 probe " + String(i + 1) + " [" + addrToHex(addr) + "]").c_str(),
           ok, "T=" + String(t, 2) + " C (85.0 or -127 means a bad read)");
  }
  Serial.println("INFO  Record the probe addresses above so the two probes can be told apart.");
}

// ---------- 4: Soil AO ----------
void testSoil() {
  long sum = 0;
  int mn = 4095, mx = 0;
  for (int i = 0; i < 20; i++) {
    int v = analogRead(PIN_SOIL_AO);
    sum += v;
    if (v < mn) mn = v;
    if (v > mx) mx = v;
    delay(50);
  }
  int avg = sum / 20;
  bool stuck = (mn == 0 && mx == 0) || (mn == 4095 && mx == 4095);
  report("Soil AO GPIO34", !stuck,
         "raw avg=" + String(avg) + " min=" + String(mn) + " max=" + String(mx) +
         " (wet soil lowers the value, dry raises it; move the probe to confirm)");
}

// ---------- 5: MH-Z14A PWM ----------
// MH-Z14A PWM: about 1004 ms cycle, range 0-2000 ppm.
// ppm = 2000 * (Th - 2 ms) / (Th + Tl - 4 ms)
void testCO2() {
  bool any = false;
  double lastPpm = -1;
  double lastCycleMs = -1;
  int good = 0;
  unsigned long start = millis();
  while (millis() - start < 6000 && good < 3) {
    unsigned long thUs = pulseIn(PIN_CO2_PWM, HIGH, 1200000UL);
    unsigned long tlUs = pulseIn(PIN_CO2_PWM, LOW, 1200000UL);
    if (thUs == 0 || tlUs == 0) continue;
    any = true;
    double thMs = thUs / 1000.0;
    double tlMs = tlUs / 1000.0;
    double cycle = thMs + tlMs;
    lastCycleMs = cycle;
    lastPpm = 2000.0 * (thMs - 2.0) / (cycle - 4.0);
    if (cycle > 900 && cycle < 1100 && lastPpm >= 0 && lastPpm <= 5000) good++;
  }
  if (!any) {
    report("MH-Z14A PWM GPIO36", false,
           "no pulses in 6 s (check PWM wire, GND shared with ESP32, 5 V supply, and that the sensor is warmed up for about 3 min)");
    return;
  }
  report("MH-Z14A PWM GPIO36", good >= 1,
         "last cycle=" + String(lastCycleMs, 0) + " ms, CO2~" + String(lastPpm, 0) +
         " ppm (valid cycles: " + String(good) + ")");
}

void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println();
  Serial.println("=== Sensor ESP32 wiring test (Claude_Wiring_Test_Sensor_ESP32) ===");

  pinMode(PIN_CO2_PWM, INPUT);
  dht1.begin();
  dht2.begin();
  delay(1500);

  testDHT(dht1, "DHT11 #1 GPIO27", PIN_DHT1);
  testDHT(dht2, "DHT11 #2 GPIO32", PIN_DHT2);
  testDS18B20();
  testSoil();
  testCO2();

  Serial.printf("=== SUMMARY: %d passed, %d failed ===\n", passCount, failCount);
}

void loop() {
}
