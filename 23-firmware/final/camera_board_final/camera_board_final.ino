// camera_board_final.ino  (final, camera board, 19 Dec 2026)
// Based on camerascode_controller.ino v2.1 (imaging light on relay CH5) plus the sensor-board link,
// with the Chamber app upload merged from the Mushroom Chamber app client (20-iot/sketch/fyp_iot_client).
// The sensor board runs all control. This board only takes photos, receives the readings one way
// on GPIO32 and forwards them to the server. Nothing received from the internet switches anything.
//
// Camera board (NodeMCU-32S). Two ESP32-CAMs on opposite end walls of the box.
// Takes a photo from each camera on a schedule (interval set by command, kept in flash)
// and streams each JPEG to the laptop over USB. The laptop saves the pair and judges
// mushroom status from colour (mushroom_status.py).
//
// Camera link protocol (settled 17 Dec, unchanged):
//   controller -> camera : "CAPTURE\n"
//   camera -> controller : "CAPTURE_OK,<len>\n" + <len> raw JPEG bytes, or "CAPTURE_FAIL\n"
//   "PING\n" -> "PONG <CAM_ID>\n" is used only for the link check.
//
// Wiring (unchanged from the 4 Dec record and the 7 Dec board test):
//   Camera 1: U0T -> GPIO18 (RX), U0R <- GPIO19 (TX)   (Serial2)
//   Camera 2: U0T -> GPIO25 (RX), U0R <- GPIO26 (TX)   (Serial1)
//   DS3231  : SDA GPIO21, SCL GPIO22, VCC 3.3 V
//   Imaging light: GPIO27 -> relay board IN5 (CH5, active HIGH), see LIGHT_ENABLED / LIGHT_ACTIVE_LOW
//   Both cameras on the 5 V supply, common ground with this board.
//
// Laptop commands (USB, 115200, one per line; a bare 'c' still works):
//   c  or CAP      photo from Camera 1 then Camera 2
//   CAP1 / CAP2    photo from one camera only (use for the one-camera tests)
//   PING1 / PING2  link check, expects PONG CAM1 / PONG CAM2
//   INT <min>      set the schedule interval in minutes (1-1440), saved in flash
//   INT?           show the interval and the next scheduled time
//   AUTO ON / OFF  enable or pause the schedule (saved in flash)
//   TIME YYYY-MM-DD HH:MM:SS   set the DS3231 clock
//   LIGHT ON / OFF manual light test
//   NET?           sensor-board link and Wi-Fi state
//   STATUS, HELP
//
// Sensor readings arrive from the sensor board on GPIO32 and go to the Chamber app (iot_link.h).
// Serial1 is shared: it listens to that link, and switches to Camera 2 only while it is needed.
//   Link wiring: sensor board GPIO4 (TX) -> this board GPIO32 (RX), GND joined, 9600 8N1, 3.3 V.
//   This board never transmits on the link. Upload needs secrets.h (copy secrets.h.example);
//   without it the board is a plain camera controller and NET? reports wifi=OFF.
//
// Output per photo:  IMG <CAMn> <len> <YYYYMMDD_HHMMSS>\n  + <len> JPEG bytes + DONE <CAMn>\n
// A set is framed by "CAPTURE START <stamp>" and "CAPTURE END ok1=<0|1> ok2=<0|1>".
//
// Board: NodeMCU-32S (esp32:esp32:nodemcu-32s), esp32 core 2.0.17. Library: RTClib.

#include <Wire.h>
#include <RTClib.h>
#include "iot_link.h"
#include <Preferences.h>
#include <esp_task_wdt.h>

const int CAM1_RX = 18, CAM1_TX = 19;   // moved from 16/17 on 20 Dec (no signal there)
const int CAM2_RX = 25, CAM2_TX = 26;
HardwareSerial& CAM1 = Serial2;
HardwareSerial& CAM2 = Serial1;

// Imaging light (design brief): two 12 V LED strips, switched by channel 5 of the 8-channel relay
// board (IN5 on LIGHT_PIN, relay board GND common with this board; 12 V+ through COM5/NO5).
// On only during a capture. The board's trigger jumpers are on HIGH, so LIGHT_ACTIVE_LOW is 0.
// LIGHT_ACTIVE_LOW: 1 for a low-level-trigger module, 0 for high-level.
// For an active-low module "off" leaves the pin floating (input), because a 3.3 V HIGH may not
// switch a 5 V module fully off. The relay is therefore off at boot and while the board resets.
#define LIGHT_ENABLED    1
#define LIGHT_ACTIVE_LOW 0
const int LIGHT_PIN = 27;
const unsigned long LIGHT_SETTLE_MS = 2000;   // let the LEDs and the camera exposure settle

void lightSet(bool on) {
  if (!LIGHT_ENABLED) return;
  if (LIGHT_ACTIVE_LOW) {
    if (on) { digitalWrite(LIGHT_PIN, LOW); pinMode(LIGHT_PIN, OUTPUT); }
    else    { pinMode(LIGHT_PIN, INPUT); }
  } else {
    digitalWrite(LIGHT_PIN, on ? HIGH : LOW); pinMode(LIGHT_PIN, OUTPUT);
  }
}

const uint32_t DEFAULT_INTERVAL_MIN = 60;    // change later with INT <min>
const size_t   MAX_JPEG = 200000;            // VGA JPEG is about 13-30 kB
const unsigned long HEADER_TIMEOUT_MS = 6000;
const unsigned long BYTE_TIMEOUT_MS   = 3000;
const uint32_t LOOP_WDT_S             = 60;   // restart if loop() hangs; fed before every photo

RTC_DS3231 rtc;
Preferences prefs;
bool rtcOk = false;
uint32_t intervalMin = DEFAULT_INTERVAL_MIN;
bool autoOn = true;
uint32_t nextShotUnix = 0;          // used when the RTC is valid
unsigned long lastShotMs = 0;       // fallback when it is not

String lineBuf;
unsigned long lastCharMs = 0;

// ---------- time helpers ----------
// One checked read: a lost-power DS3231 restarts in 2000, a bad I2C read gives junk.
bool rtcRead(DateTime& t) {
  if (!rtcOk) return false;
  t = rtc.now();
  return t.isValid() && t.year() >= 2025 && t.year() <= 2099;
}

bool rtcValid() {
  DateTime t;
  return rtcRead(t);
}

String stamp() {
  DateTime t;
  if (!rtcRead(t)) return "NORTC_" + String(millis() / 1000);
  char b[20];
  snprintf(b, sizeof(b), "%04d%02d%02d_%02d%02d%02d", t.year(), t.month(), t.day(), t.hour(), t.minute(), t.second());
  return String(b);
}

String fmt(uint32_t unixT) {
  DateTime t(unixT);
  char b[24];
  snprintf(b, sizeof(b), "%04d-%02d-%02d %02d:%02d:%02d", t.year(), t.month(), t.day(), t.hour(), t.minute(), t.second());
  return String(b);
}

// Next shot on a clock boundary: with 60 min it fires at every full hour, with 30 min at :00 and :30.
void planNext() {
  DateTime t;
  if (rtcRead(t)) {
    uint32_t step = intervalMin * 60UL;
    uint32_t now = t.unixtime();
    nextShotUnix = (now / step + 1) * step;
  }
  lastShotMs = millis();
}

bool shotDue() {
  if (!autoOn) return false;
  DateTime t;
  if (rtcRead(t)) {
    uint32_t now = t.unixtime();
    if (nextShotUnix > now + intervalMin * 60UL) planNext();   // clock went back or plan was junk
    return now >= nextShotUnix;
  }
  return millis() - lastShotMs >= intervalMin * 60000UL;
}

// ---------- camera link ----------
String readCamLine(HardwareSerial& cam, unsigned long timeoutMs) {
  String line;
  unsigned long t0 = millis();
  while (millis() - t0 < timeoutMs) {
    while (cam.available()) {
      char c = cam.read();
      if (c == '\n') { line.trim(); return line; }
      if (c != '\r' && line.length() < 200) line += c;
    }
    delay(1);
  }
  return "";
}

bool pingCam(HardwareSerial& cam, const char* name) {
  while (cam.available()) cam.read();
  cam.print("PING\n");
  unsigned long t0 = millis();
  while (millis() - t0 < 2000) {
    String l = readCamLine(cam, 2000 - (millis() - t0));
    if (l.length() == 0) break;
    if (l.startsWith("PONG")) { Serial.printf("%s link OK: %s\n", name, l.c_str()); return true; }
    Serial.printf("%s says: %s\n", name, l.c_str());   // e.g. CAMERA_FAIL: wired, but the camera did not start
  }
  Serial.printf("ERROR %s no PONG\n", name);
  return false;
}

// Get one JPEG into RAM, check it, then stream it to the laptop.
bool captureOnce(HardwareSerial& cam, const char* name, const String& st) {
  esp_task_wdt_reset();
  while (cam.available()) cam.read();          // drop boot text and stale bytes
  cam.print("CAPTURE\n");

  String header;
  unsigned long t0 = millis();
  while (millis() - t0 < HEADER_TIMEOUT_MS) {
    String l = readCamLine(cam, HEADER_TIMEOUT_MS - (millis() - t0));
    if (l.length() == 0) break;
    if (l.startsWith("CAPTURE_OK,") || l.startsWith("CAPTURE_FAIL")) { header = l; break; }
    Serial.printf("%s says: %s\n", name, l.c_str());
  }
  if (header.length() == 0)          { Serial.printf("ERROR %s no reply to CAPTURE\n", name); return false; }
  if (header.startsWith("CAPTURE_FAIL")) { Serial.printf("ERROR %s camera capture failed\n", name); return false; }

  long len = header.substring(11).toInt();
  if (len <= 0 || (size_t)len > MAX_JPEG) { Serial.printf("ERROR %s bad length %ld\n", name, len); return false; }

  uint8_t* buf = (uint8_t*)malloc(len);
  if (!buf) { Serial.printf("ERROR %s out of memory for %ld bytes\n", name, len); return false; }

  cam.setTimeout(BYTE_TIMEOUT_MS);
  size_t got = cam.readBytes(buf, len);
  if ((long)got != len) {
    Serial.printf("ERROR %s stalled at %u of %ld bytes\n", name, (unsigned)got, len);
    free(buf);
    return false;
  }
  // JPEG sanity check: starts FF D8, ends FF D9 (allow a few padding bytes).
  bool soi = buf[0] == 0xFF && buf[1] == 0xD8;
  bool eoi = false;
  for (long i = len - 2; i >= 0 && i >= len - 32; i--) {
    if (buf[i] == 0xFF && buf[i + 1] == 0xD9) { eoi = true; break; }
  }
  if (!soi || !eoi) {
    Serial.printf("ERROR %s corrupt JPEG (start %d, end %d)\n", name, soi, eoi);
    free(buf);
    return false;
  }

  Serial.printf("IMG %s %ld %s\n", name, len, st.c_str());
  Serial.write(buf, len);
  Serial.printf("\nDONE %s\n", name);
  free(buf);
  return true;
}

bool capturePhoto(HardwareSerial& cam, const char* name, const String& st) {
  if (captureOnce(cam, name, st)) return true;
  Serial.printf("RETRY %s\n", name);
  delay(500);
  return captureOnce(cam, name, st);
}

void captureSet(bool use1, bool use2) {
  iotHold();                             // no server sync while the JPEG buffer is in use
  String st = stamp();
  Serial.printf("CAPTURE START %s\n", st.c_str());
  if (LIGHT_ENABLED) { lightSet(true); delay(LIGHT_SETTLE_MS); }
  bool ok1 = use1 ? capturePhoto(CAM1, "CAM1", st) : false;
  bool ok2 = false;
  if (use2) { useCam2(); ok2 = capturePhoto(CAM2, "CAM2", st); useLink(); }
  lightSet(false);
  Serial.printf("CAPTURE END ok1=%d ok2=%d\n", ok1, ok2);
  iotRelease();                          // uploads start again at the next fresh link line
}

// ---------- Serial1: Camera 2 or the sensor-board link ----------
void useCam2() {
  linkPoll(CAM2);                        // parse the lines already received; end() discards them
  CAM2.end();
  CAM2.setRxBufferSize(4096);
  CAM2.begin(115200, SERIAL_8N1, CAM2_RX, CAM2_TX);
  CAM2.setRxFIFOFull(32);
  delay(20);
}

void useLink() {
  CAM2.end();
  pinMode(CAM2_TX, OUTPUT); digitalWrite(CAM2_TX, HIGH);   // keep Camera 2's input idle
  CAM2.setRxBufferSize(1024);
  CAM2.begin(LINK_BAUD, SERIAL_8N1, LINK_RX, -1);
  linkResync();                          // drop the half line left from before the switch
}

// ---------- commands ----------
void printStatus() {
  Serial.printf("STATUS rtc=%s time=%s interval_min=%u auto=%s",
                rtcOk ? (rtcValid() ? "OK" : "NOT_SET") : "MISSING",
                rtcValid() ? fmt(rtc.now().unixtime()).c_str() : "-",
                intervalMin, autoOn ? "ON" : "OFF");
  if (autoOn && rtcValid()) Serial.printf(" next=%s", fmt(nextShotUnix).c_str());
  else if (autoOn) Serial.printf(" next_in_s=%lu", (intervalMin * 60000UL - (millis() - lastShotMs)) / 1000);
  Serial.println();
}

void help() {
  Serial.println("Commands: c | CAP | CAP1 | CAP2 | PING1 | PING2 | LIGHT ON | LIGHT OFF | INT <min> | INT? | AUTO ON | AUTO OFF | TIME YYYY-MM-DD HH:MM:SS | NET? | STATUS | HELP");
}

void handle(String cmd) {
  cmd.trim();
  if (cmd.length() == 0) return;
  String up = cmd; up.toUpperCase();

  if (up == "C" || up == "CAP") captureSet(true, true);
  else if (up == "CAP1") captureSet(true, false);
  else if (up == "CAP2") captureSet(false, true);
  else if (up == "PING1") pingCam(CAM1, "CAM1");
  else if (up == "PING2") { useCam2(); pingCam(CAM2, "CAM2"); useLink(); }
  else if (up == "NET?") iotStatus();
  else if (up == "INT?") printStatus();
  else if (up.startsWith("INT ")) {
    long m = up.substring(4).toInt();
    if (m < 1 || m > 1440) { Serial.println("ERROR interval must be 1-1440 min"); return; }
    intervalMin = m;
    prefs.putUInt("int_min", intervalMin);
    planNext();
    Serial.printf("OK interval set to %u min\n", intervalMin);
    printStatus();
  }
  else if (up == "AUTO ON" || up == "AUTO OFF") {
    autoOn = (up == "AUTO ON");
    prefs.putBool("auto", autoOn);
    planNext();
    Serial.printf("OK schedule %s\n", autoOn ? "ON" : "OFF");
  }
  else if (up.startsWith("TIME ")) {
    int Y, M, D, h, m, s;
    if (!rtcOk || sscanf(cmd.c_str() + 5, "%d-%d-%d %d:%d:%d", &Y, &M, &D, &h, &m, &s) != 6) {
      Serial.println("ERROR use TIME YYYY-MM-DD HH:MM:SS (DS3231 must be present)");
      return;
    }
    rtc.adjust(DateTime(Y, M, D, h, m, s));
    planNext();
    Serial.printf("OK time set to %s\n", fmt(rtc.now().unixtime()).c_str());
  }
  else if (up == "LIGHT ON" || up == "LIGHT OFF") {
    if (!LIGHT_ENABLED) { Serial.println("ERROR light disabled (LIGHT_ENABLED 0)"); return; }
    lightSet(up == "LIGHT ON");
    Serial.printf("OK light %s\n", up == "LIGHT ON" ? "ON" : "OFF");
  }
  else if (up == "STATUS") printStatus();
  else if (up == "HELP") help();
  else Serial.printf("ERROR unknown command: %s\n", cmd.c_str());
}

// Line input with an idle timeout, so the old scripts that send a bare 'c' still work.
void pollUsb() {
  while (Serial.available()) {
    char c = Serial.read();
    lastCharMs = millis();
    if (c == '\n' || c == '\r') { String l = lineBuf; lineBuf = ""; handle(l); }
    else if (lineBuf.length() < 64) lineBuf += c;
  }
  if (lineBuf.length() && millis() - lastCharMs > 300) { String l = lineBuf; lineBuf = ""; handle(l); }
}

void setup() {
  lightSet(false);                       // relay off from the first moment
  Serial.begin(115200);
  CAM1.setRxBufferSize(4096);
  CAM1.begin(115200, SERIAL_8N1, CAM1_RX, CAM1_TX);
  CAM1.setRxFIFOFull(32);                // read the hardware FIFO early (tried for short photos on 20 Dec: no effect)
  useLink();

  Wire.begin(21, 22);
  rtcOk = rtc.begin();

  prefs.begin("camcfg", false);
  intervalMin = prefs.getUInt("int_min", DEFAULT_INTERVAL_MIN);
  autoOn = prefs.getBool("auto", true);

  delay(2500);   // cameras need about 2 s after power-up to warm up
  Serial.println("FYP CAMERA BOARD FINAL READY (photos + sensor link + app upload)");
  if (!rtcOk) Serial.println("WARN DS3231 not found, schedule uses the board timer");
  else if (!rtcValid()) Serial.println("WARN DS3231 time not set, send TIME YYYY-MM-DD HH:MM:SS");
  planNext();
  printStatus();
  help();
  esp_task_wdt_init(LOOP_WDT_S, true);       // panic and restart on a hang
  enableLoopWDT();
  iotBegin();
}

unsigned long lastCheckMs = 0;

void loop() {
  pollUsb();
  linkPoll(CAM2);
  if (millis() - lastCheckMs >= 1000) {     // check the schedule once a second
    lastCheckMs = millis();
    if (shotDue()) {
      captureSet(true, true);
      planNext();
      printStatus();
    }
  }
  delay(5);
}
