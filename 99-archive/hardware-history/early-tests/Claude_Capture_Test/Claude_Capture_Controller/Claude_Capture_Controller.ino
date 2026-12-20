// Claude_Capture_Controller.ino
// Camera ESP32 (NodeMCU-32S). Takes a photo from Camera 1 and Camera 2 on request,
// and streams each JPEG to the laptop over USB.
//
// Wiring (from the 4 Dec record, also used by your working full-system test):
//   Camera 1: RX = GPIO16, TX = GPIO17 (Serial2)
//   Camera 2: RX = GPIO25, TX = GPIO26 (Serial1)
//   DS3231 RTC: SDA = GPIO21, SCL = GPIO22 (not needed for capture, kept out of this sketch)
//
// Commands from the laptop (USB Serial, 115200):
//   'c'  take one photo from each camera
//
// Output to the laptop:
//   Text lines for status, and for each photo:
//     IMG <CAMn> <len>\n
//   followed by exactly <len> raw JPEG bytes. Use save_photos.py to split and save them.
//
// Board: NodeMCU-32S (esp32:esp32:nodemcu-32s), esp32 core 2.0.17.

const int CAM1_RX = 16;
const int CAM1_TX = 17;
const int CAM2_RX = 25;
const int CAM2_TX = 26;

HardwareSerial& CAM1 = Serial2;
HardwareSerial& CAM2 = Serial1;

// Read one line from a camera, skipping its boot text. Returns "" on timeout.
String readCamLine(HardwareSerial& cam, unsigned long timeoutMs) {
  String line;
  unsigned long t0 = millis();
  while (millis() - t0 < timeoutMs) {
    while (cam.available()) {
      char c = cam.read();
      if (c == '\n') {
        line.trim();
        return line;
      }
      if (c != '\r') line += c;
    }
    delay(1);
  }
  return "";
}

// Ask one camera for a photo and stream it to USB. Returns true on success.
bool capturePhoto(HardwareSerial& cam, const char* name) {
  while (cam.available()) cam.read();     // clear old bytes, including boot text
  cam.print("CAPTURE\n");

  // Wait for the header, ignoring any other lines the camera sends first.
  String header;
  unsigned long t0 = millis();
  while (millis() - t0 < 5000) {
    String line = readCamLine(cam, 5000 - (millis() - t0));
    if (line.length() == 0) break;
    if (line.startsWith("CAPTURE_OK,") || line.startsWith("CAPTURE_FAIL")) {
      header = line;
      break;
    }
    Serial.println(String(name) + " says: " + line);
  }

  if (header.length() == 0) {
    Serial.printf("ERROR %s no reply to CAPTURE\n", name);
    return false;
  }
  if (header.startsWith("CAPTURE_FAIL")) {
    Serial.printf("ERROR %s camera capture failed\n", name);
    return false;
  }

  unsigned long len = header.substring(String("CAPTURE_OK,").length()).toInt();
  if (len == 0) {
    Serial.printf("ERROR %s bad length in header\n", name);
    return false;
  }

  // Stream the JPEG. Send the header first so the laptop knows how many bytes follow.
  Serial.printf("IMG %s %lu\n", name, len);
  cam.setTimeout(3000);
  uint8_t chunk[256];
  unsigned long remaining = len;
  while (remaining > 0) {
    size_t want = remaining > sizeof(chunk) ? sizeof(chunk) : remaining;
    size_t got = cam.readBytes(chunk, want);
    if (got == 0) {
      Serial.printf("ERROR %s stalled with %lu bytes left\n", name, remaining);
      return false;
    }
    Serial.write(chunk, got);
    remaining -= got;
  }
  Serial.printf("DONE %s\n", name);
  return true;
}

void setup() {
  Serial.begin(115200);
  CAM1.begin(115200, SERIAL_8N1, CAM1_RX, CAM1_TX);
  CAM2.begin(115200, SERIAL_8N1, CAM2_RX, CAM2_TX);
  delay(1500);
  Serial.println("FYP CAPTURE CONTROLLER READY. Send 'c' to take one photo from each camera.");
}

void loop() {
  if (Serial.available()) {
    char c = Serial.read();
    if (c == 'c') {
      Serial.println("CAPTURE START");
      capturePhoto(CAM1, "CAM1");
      capturePhoto(CAM2, "CAM2");
      Serial.println("CAPTURE END");
    }
  }
}
