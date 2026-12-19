/* Claude_ revision, 2026-12-04, of observed/Main_UART_Monitor.ino.
 * Only change: the newline check had a real line break inside the quotes
 * ('<line break>'), which does not compile. It is now '\n'.
 * Target: camera-controller NodeMCU-32S. Original file left untouched.
 */
/* FYP conversation reconstruction — 2026-12-04.
 * Original Arduino files were not supplied. Functional code below was
 * reconstructed from the visible conversation; whitespace/comments may differ.
 * Read code/README.md for status, target board, and limitations.
 */
// Observed: readable Camera 1 messages reached the main controller.
// This is a receive-only diagnostic; it sends no CAPTURE commands.
// Printable-character filtering can hide byte errors; it is not a link CRC.
HardwareSerial Camera1(2);
HardwareSerial Camera2(1);

String line1 = "";
String line2 = "";

void readCamera(HardwareSerial &cam, String &buffer, const char *name) {
  while (cam.available()) {
    char c = cam.read();
    if (c == '\n') {
      if (buffer.length() > 0) {
        Serial.print("[");
        Serial.print(name);
        Serial.print("] ");
        Serial.println(buffer);
        buffer = "";
      }
    } else if (c >= 32 && c <= 126) {
      if (buffer.length() < 150) {
        buffer += c;
      }
    }
  }
}

void setup() {
  Serial.begin(115200);
  Camera1.begin(115200, SERIAL_8N1, 16, 17);
  Camera2.begin(115200, SERIAL_8N1, 25, 26);
  Serial.println("FYP MAIN CONTROLLER READY");
  Serial.println("Monitoring both cameras...");
}

void loop() {
  readCamera(Camera1, line1, "CAMERA 1");
  readCamera(Camera2, line2, "CAMERA 2");
}
