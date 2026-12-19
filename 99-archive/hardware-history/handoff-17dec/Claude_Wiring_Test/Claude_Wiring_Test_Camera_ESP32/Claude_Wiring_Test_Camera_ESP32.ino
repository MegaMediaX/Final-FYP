// Claude_Wiring_Test_Camera_ESP32.ino
// Wiring test for the CAMERA ESP32 (NodeMCU-32S), from the FYP record of 4 Dec 2026.
//
// Checks (one PASS/FAIL line each on Serial, 115200 baud, USB):
//   1. DS3231 RTC on I2C: SDA = GPIO21 (P21), SCL = GPIO22 (P22), 3V3 and GND
//        - device answers at 0x68
//        - oscillator-stop flag is clear
//        - seconds advance over about 2 s
//   2. Camera 1 UART link: RX = GPIO16 (P16), TX = GPIO17 (P17), via Serial2
//   3. Camera 2 UART link: RX = GPIO25 (P25), TX = GPIO26 (P26), via Serial1
//
// Each UART link has two modes, chosen by LINK_TEST_MODE:
//   MODE_PING     (default) Send "PING" to the ESP32-CAM and expect "PONG" back.
//                 Needs Claude_Wiring_Test_ESP32CAM flashed on the camera.
//   MODE_LOOPBACK Controller only. Unplug the camera, join controller TX to RX
//                 for that link (P17 to P16 for link 1, P26 to P25 for link 2),
//                 and expect the exact string sent back. This tests the
//                 controller's own UART pair with no camera attached.
//
// Board: NodeMCU-32S (esp32:esp32:nodemcu-32s) or ESP32 Dev Module.
// No external libraries are needed (uses Wire and HardwareSerial from the core).

#include <Wire.h>

#define LINK_TEST_MODE_PING     0
#define LINK_TEST_MODE_LOOPBACK 1
#define LINK_TEST_MODE LINK_TEST_MODE_PING   // change to LINK_TEST_MODE_LOOPBACK for loopback

const int RTC_SDA = 21;
const int RTC_SCL = 22;
const uint8_t RTC_ADDR = 0x68;

const int CAM1_RX = 16;   // receives Camera 1 U0T
const int CAM1_TX = 17;   // sends to Camera 1 U0R
const int CAM2_RX = 25;   // receives Camera 2 U0T
const int CAM2_TX = 26;   // sends to Camera 2 U0R

HardwareSerial& CAM1 = Serial2;
HardwareSerial& CAM2 = Serial1;

int passCount = 0;
int failCount = 0;

void report(const char* name, bool ok, const String& detail) {
  if (ok) passCount++; else failCount++;
  Serial.printf("%s  %s - %s\n", ok ? "PASS" : "FAIL", name, detail.c_str());
}

uint8_t bcdToDec(uint8_t v) { return (v >> 4) * 10 + (v & 0x0F); }

bool readRtc(uint8_t& sec, uint8_t& min, uint8_t& hour, uint8_t& day, uint8_t& mon, uint8_t& year) {
  Wire.beginTransmission(RTC_ADDR);
  Wire.write(0x00);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(RTC_ADDR, (uint8_t)7) != 7) return false;
  sec  = bcdToDec(Wire.read() & 0x7F);
  min  = bcdToDec(Wire.read() & 0x7F);
  hour = bcdToDec(Wire.read() & 0x3F);
  Wire.read();                       // day of week
  day  = bcdToDec(Wire.read() & 0x3F);
  mon  = bcdToDec(Wire.read() & 0x1F);
  year = bcdToDec(Wire.read());
  return true;
}

// ---------- 1: DS3231 ----------
void testRTC() {
  Wire.begin(RTC_SDA, RTC_SCL);
  Wire.setClock(100000);

  Wire.beginTransmission(RTC_ADDR);
  uint8_t err = Wire.endTransmission();
  if (err != 0) {
    report("DS3231 present at 0x68", false,
           "no ACK (err " + String(err) + "). Check 3V3, GND, SDA=P21, SCL=P22");
    return;
  }
  report("DS3231 present at 0x68", true, "ACK received");

  // Oscillator-stop flag: status register 0x0F, bit 7
  Wire.beginTransmission(RTC_ADDR);
  Wire.write(0x0F);
  Wire.endTransmission(false);
  Wire.requestFrom(RTC_ADDR, (uint8_t)1);
  uint8_t status = Wire.read();
  bool osf = status & 0x80;
  report("DS3231 oscillator running", !osf,
         osf ? "OSF set: time was lost, set the clock" : "OSF clear");

  uint8_t s1, mi1, h1, d1, mo1, y1, s2, mi2, h2, d2, mo2, y2;
  if (!readRtc(s1, mi1, h1, d1, mo1, y1)) {
    report("DS3231 time read", false, "read failed");
    return;
  }
  delay(2100);
  if (!readRtc(s2, mi2, h2, d2, mo2, y2)) {
    report("DS3231 time read", false, "second read failed");
    return;
  }
  int diff = (s2 - s1 + 60) % 60;
  bool advancing = (diff >= 1 && diff <= 3);
  char buf[40];
  snprintf(buf, sizeof(buf), "20%02d-%02d-%02d %02d:%02d:%02d -> %02d",
           y1, mo1, d1, h1, mi1, s1, s2);
  report("DS3231 time advancing", advancing, String(buf) + " (expected +2 s)");
}

// ---------- UART link helpers ----------
void flushLink(HardwareSerial& s) {
  while (s.available()) s.read();
}

// Read one line within timeoutMs. Returns "" on timeout.
String readLine(HardwareSerial& s, unsigned long timeoutMs) {
  String line;
  unsigned long t0 = millis();
  while (millis() - t0 < timeoutMs) {
    while (s.available()) {
      char c = s.read();
      if (c == '\n') {
        line.trim();
        if (line.length()) return line;
      } else if (c != '\r') {
        line += c;
      }
    }
    delay(1);
  }
  return "";
}

// Ping test: send PING, expect a line containing PONG.
void testLinkPing(HardwareSerial& s, const char* name) {
  flushLink(s);
  s.print("PING\n");
  String got;
  unsigned long t0 = millis();
  bool pong = false;
  while (millis() - t0 < 3000) {
    String line = readLine(s, 3000 - (millis() - t0));
    if (line.length() == 0) break;
    got = line;
    if (line.indexOf("PONG") >= 0) { pong = true; break; }
    Serial.println("INFO  " + String(name) + " says: " + line);
  }
  if (pong) {
    report(name, true, "got '" + got + "'");
  } else {
    report(name, false, "no PONG in 3 s. Check the link wires (cam TX to P16/P25, P17/P26 to cam RX), shared GND, "
           "camera power, and that the camera runs Claude_Wiring_Test_ESP32CAM with EN/IO0 jumpers removed");
  }
}

// Loopback test: controller TX joined to its own RX, camera unplugged.
void testLinkLoopback(HardwareSerial& s, const char* name) {
  flushLink(s);
  const String probe = "LOOP1234";
  s.print(probe + "\n");
  String got = readLine(s, 500);
  if (got == probe) {
    report(name, true, "echoed '" + got + "'");
  } else {
    report(name, false, "expected '" + probe + "', got '" + got +
           "'. Check the jumper joins this link's TX to its RX");
  }
}

void testLink(HardwareSerial& s, const char* name, int rx, int tx) {
  s.begin(115200, SERIAL_8N1, rx, tx);
  delay(100);
  if (LINK_TEST_MODE == LINK_TEST_MODE_LOOPBACK) {
    testLinkLoopback(s, name);
  } else {
    testLinkPing(s, name);
  }
}

void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println();
  Serial.println("=== Camera ESP32 wiring test (Claude_Wiring_Test_Camera_ESP32) ===");
  Serial.println(LINK_TEST_MODE == LINK_TEST_MODE_LOOPBACK ? "Mode: LOOPBACK" : "Mode: PING");

  testRTC();
  testLink(CAM1, "Camera 1 UART link P16/P17", CAM1_RX, CAM1_TX);
  testLink(CAM2, "Camera 2 UART link P25/P26", CAM2_RX, CAM2_TX);

  Serial.printf("=== SUMMARY: %d passed, %d failed ===\n", passCount, failCount);
}

void loop() {
}
