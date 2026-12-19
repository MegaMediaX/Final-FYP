/*
  Relay channel test - one channel at a time - FYP Mushroom Chamber, sensor ESP32
  Relay board: 8-ch opto, jumpers on H (active HIGH: HIGH = ON, LOW = OFF).

  Serial Monitor at 115200, "No line ending" or "Newline" both work.
    1..7  -> switch ONLY that channel ON (every other channel forced OFF first)
    0     -> all channels OFF
  Every channel switches itself OFF after its time limit (cooler halves shorter).
  CH6 (hot half) and CH7 (cold half) can never be ON together.
  A channel with pin 255 has no ESP32 pin yet and is skipped.
*/
struct Ch { const char *name; uint8_t pin; uint32_t maxMs; };

Ch CH[8] = {
  {"-",                 255, 0},
  {"CH1 humidifier",     18, 10000},
  {"CH2 pump",           19,  3000},
  {"CH3 chamber fans",   23, 10000},
  {"CH4 cooler fans",    25, 10000},
  {"CH5 camera LED",    255, 10000},   // driven by camera ESP32 GPIO27, not this board
  {"CH6 cooler HOT",     14,  5000},
  {"CH7 cooler COLD",    13,  5000},
};

int active = 0;
uint32_t onAt = 0;

void allOff() {
  for (int i = 1; i <= 7; i++) if (CH[i].pin != 255) { digitalWrite(CH[i].pin, LOW); pinMode(CH[i].pin, OUTPUT); digitalWrite(CH[i].pin, LOW); }
  active = 0;
}

void setup() {
  allOff();
  Serial.begin(115200);
  delay(500);
  Serial.println();
  Serial.println("=== RELAY CHANNEL TEST: all channels OFF ===");
  for (int i = 1; i <= 7; i++)
    Serial.printf("  %d = %-18s pin %s  max %lus\n", i, CH[i].name,
                  CH[i].pin == 255 ? "NOT SET" : String(CH[i].pin).c_str(), CH[i].maxMs / 1000);
  Serial.println("Type 1..7 to test ONE channel, 0 = all OFF.");
}

void loop() {
  if (active && millis() - onAt >= CH[active].maxMs) {
    Serial.printf("%s -> OFF (time limit)\n", CH[active].name);
    allOff();
  }
  if (!Serial.available()) return;
  char c = Serial.read();
  if (c == '\n' || c == '\r' || c == ' ') return;
  if (c == '0') { allOff(); Serial.println("ALL OFF"); return; }
  if (c < '1' || c > '7') { Serial.println("Type 1..7 or 0"); return; }
  int n = c - '0';
  allOff();
  if (CH[n].pin == 255) { Serial.printf("%s has no pin set - skipped, all OFF\n", CH[n].name); return; }
  if (n == 6 || n == 7) { digitalWrite(CH[4].pin, HIGH); delay(2000); }   // Peltier only with its fans
  digitalWrite(CH[n].pin, HIGH);
  active = n; onAt = millis();
  Serial.printf("%s -> ON (pin %d) for %lus, everything else OFF\n", CH[n].name, CH[n].pin, CH[n].maxMs / 1000);
}
