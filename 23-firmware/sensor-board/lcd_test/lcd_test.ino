// LCD test: 16x2 LCD with I2C backpack. SDA = GPIO21, SCL = GPIO22. All relays held OFF.
#include <Wire.h>
const uint8_t RELAYS[] = {18, 19, 23, 25, 27, 14, 13};
uint8_t addr = 0;                                   // found by scan (usually 0x27 or 0x3F)

void expander(uint8_t v) { Wire.beginTransmission(addr); Wire.write(v | 0x08); Wire.endTransmission(); }  // 0x08 = backlight
void nibble(uint8_t v) { expander(v | 0x04); delayMicroseconds(1); expander(v); delayMicroseconds(50); }   // 0x04 = E
void send(uint8_t v, uint8_t rs) { nibble((v & 0xF0) | rs); nibble((v << 4) | rs); }
void cmd(uint8_t c) { send(c, 0); if (c < 4) delay(2); }
void line(uint8_t row, String t) {
  while (t.length() < 16) t += ' ';
  cmd(row ? 0xC0 : 0x80);
  for (uint8_t i = 0; i < 16; i++) send(t[i], 1);
}
bool present(uint8_t a) { Wire.beginTransmission(a); return Wire.endTransmission() == 0; }

void lcdInit() {
  delay(50);
  for (uint8_t i = 0; i < 3; i++) { nibble(0x30); delay(5); }
  nibble(0x20);                                     // 4-bit mode
  cmd(0x28); cmd(0x0C); cmd(0x06); cmd(0x01);
}

void setup() {
  for (uint8_t p : RELAYS) { pinMode(p, OUTPUT); digitalWrite(p, LOW); }
  Serial.begin(115200);
  Wire.begin(21, 22);
  delay(500);
}

void loop() {
  if (!addr || !present(addr)) {
    addr = 0;
    for (uint8_t a = 0x20; a <= 0x3F && !addr; a++) if (present(a)) addr = a;
    if (!addr) { Serial.println("LCD not found: check SDA=21, SCL=22, VCC, GND"); delay(2000); return; }
    Serial.printf("LCD found at 0x%02X\n", addr);
    lcdInit();
    line(0, "Mushroom chamber");
  }
  line(1, "LCD OK  " + String(millis() / 1000) + " s");
  delay(1000);
}
