/*
  Sensor-only check - FYP Mushroom Chamber, sensor controller (NodeMCU-32S)
  READ-ONLY. All relay inputs (GPIO18, 19, 23, 25, 13, 14) are driven LOW = OFF
  (active-high board) as the very first thing in setup() and re-asserted every loop.
  No actuator is ever switched on.

  Sensors:
    DHT22      : GPIO27
    DS18B20 x2 : GPIO33 (4.7k pull-up to 3V3)
    MH-Z14A    : UART2 RX=GPIO16 <- sensor TXD, TX=GPIO17 -> sensor RXD
    Soil 1/2   : AO on GPIO34 / GPIO35, VCC pulsed from GPIO26 (sensor power only, not a relay)
    Float      : GPIO36 (SVP) divider, raw ADC printed

  Output every 3 s, one line per sensor, then a summary line.
*/
#include <OneWire.h>
#include <DallasTemperature.h>
#include <DHT.h>

const uint8_t RELAY_PINS[] = {18, 19, 23, 25, 13, 14};

const uint8_t DHT_PIN = 27;
const uint8_t DS_PIN = 33;
const uint8_t SOIL_PWR_PIN = 26;
const uint8_t SOIL_AO[2] = {34, 35};
const int SOIL_DRY_RAW[2] = {4095, 4095};
const int SOIL_WET_RAW[2] = {1331, 1734};
const uint8_t LVL_PIN = 36;
const int CO2_RX = 16, CO2_TX = 17;

DHT dht(DHT_PIN, DHT22);
OneWire dsWire(DS_PIN);
DallasTemperature ds(&dsWire);
HardwareSerial co2(2);
static const uint8_t CO2_CMD_READ[9] = {0xFF, 0x01, 0x86, 0, 0, 0, 0, 0, 0x79};

static void relaysOff() {
  for (uint8_t i = 0; i < sizeof(RELAY_PINS); i++) {
    digitalWrite(RELAY_PINS[i], LOW);
    pinMode(RELAY_PINS[i], OUTPUT);
    digitalWrite(RELAY_PINS[i], LOW);
  }
}

static int readCo2(uint8_t *rawOut) {
  while (co2.available()) co2.read();
  co2.write(CO2_CMD_READ, 9);
  uint8_t buf[9]; uint8_t n = 0; uint32_t t0 = millis();
  while (millis() - t0 < 300 && n < 9) {
    if (!co2.available()) continue;
    uint8_t b = co2.read();
    if (n == 0 && b != 0xFF) continue;
    if (n == 1 && b != 0x86) { n = 0; continue; }
    buf[n++] = b;
  }
  if (n < 9) return -1;                       // no reply
  uint8_t s = 0; for (int i = 1; i < 8; i++) s += buf[i];
  if ((uint8_t)(~s + 1) != buf[8]) return -2; // bad checksum
  memcpy(rawOut, buf, 9);
  return buf[2] * 256 + buf[3];
}

void setup() {
  relaysOff();
  pinMode(SOIL_PWR_PIN, OUTPUT); digitalWrite(SOIL_PWR_PIN, LOW);
  Serial.begin(115200);
  delay(500);
  analogReadResolution(12);
  analogSetPinAttenuation(LVL_PIN, ADC_11db);
  dht.begin();
  ds.begin();
  ds.setResolution(12);
  co2.begin(9600, SERIAL_8N1, CO2_RX, CO2_TX);
  Serial.println();
  Serial.println("=== SENSOR-ONLY CHECK (all relays OFF: GPIO18,19,23,25,13,14 = LOW) ===");
  Serial.printf("DS18B20 devices found on GPIO33: %d\n", ds.getDeviceCount());
  DeviceAddress a;
  for (uint8_t i = 0; i < ds.getDeviceCount(); i++) {
    if (ds.getAddress(a, i)) {
      Serial.printf("  probe %d addr ", i + 1);
      for (int k = 0; k < 8; k++) Serial.printf("%02X", a[k]);
      Serial.println();
    }
  }
}

void loop() {
  relaysOff();
  static uint32_t last = 0;
  if (millis() - last < 3000 && last != 0) return;
  last = millis();
  uint32_t sec = millis() / 1000;

  // DHT22
  float h = dht.readHumidity(), t = dht.readTemperature();
  if (isnan(h) || isnan(t)) Serial.printf("[%lus] DHT22   : FAIL (no reading)\n", sec);
  else Serial.printf("[%lus] DHT22   : T=%.1f C  RH=%.1f %%\n", sec, t, h);

  // DS18B20
  ds.requestTemperatures();
  uint8_t cnt = ds.getDeviceCount();
  Serial.printf("[%lus] DS18B20 : count=%d", sec, cnt);
  for (uint8_t i = 0; i < cnt; i++) {
    float c = ds.getTempCByIndex(i);
    if (c == DEVICE_DISCONNECTED_C) Serial.printf("  p%d=FAIL", i + 1);
    else Serial.printf("  p%d=%.2f C", i + 1, c);
  }
  if (cnt == 0) Serial.print("  (no probes found)");
  Serial.println();

  // CO2
  uint8_t raw[9];
  int ppm = readCo2(raw);
  if (ppm == -1) Serial.printf("[%lus] MH-Z14A : FAIL (no UART reply)\n", sec);
  else if (ppm == -2) Serial.printf("[%lus] MH-Z14A : FAIL (bad checksum)\n", sec);
  else Serial.printf("[%lus] MH-Z14A : CO2=%d ppm%s\n", sec, ppm, sec < 180 ? "  (warming up, 3 min)" : "");

  // Soil (sensor power pin only)
  digitalWrite(SOIL_PWR_PIN, HIGH);
  delay(200);
  int sr[2];
  for (int p = 0; p < 2; p++) {
    long sum = 0;
    for (int i = 0; i < 10; i++) sum += analogRead(SOIL_AO[p]);
    sr[p] = sum / 10;
  }
  digitalWrite(SOIL_PWR_PIN, LOW);
  Serial.printf("[%lus] Soil    :", sec);
  for (int p = 0; p < 2; p++) {
    int pct = constrain(map(sr[p], SOIL_DRY_RAW[p], SOIL_WET_RAW[p], 0, 100), 0, 100);
    if (sr[p] < 50) Serial.printf("  p%d raw=%d FAULT(no signal)", p + 1, sr[p]);
    else Serial.printf("  p%d raw=%d (%d %%)", p + 1, sr[p], pct);
  }
  Serial.println();

  // Float switch
  long ls = 0, lm = 0;
  for (int i = 0; i < 32; i++) { ls += analogRead(LVL_PIN); lm += analogReadMilliVolts(LVL_PIN); }
  int lr = ls / 32, lmv = lm / 32;
  Serial.printf("[%lus] Float   : raw=%d  mv=%d  %s\n", sec, lr, lmv,
                lr < 100 ? "(LOW/open)" : (lr > 850 ? "(above ~850 threshold)" : "(below ~850 threshold)"));

  Serial.printf("[%lus] Relays  : all OFF\n", sec);
  Serial.println("----");
}
