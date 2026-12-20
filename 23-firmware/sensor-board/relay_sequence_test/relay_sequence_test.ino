/*
  Relay sequence test - sensor ESP32 (NodeMCU-32S), relay board active HIGH.
  Serial Monitor 115200.   G = start the sequence    0 = stop, everything OFF
  Nothing switches until G is sent. One channel at a time, 45 s gap between them.
  Peltier steps: CH4 hot-side fans start 2 s before the TEC and run on 60 s after.
  CH5 (LED strips) is on the camera board and is not tested here.
*/
const uint8_t HUM = 18, PUMP = 19, FANS = 23, HOTFANS = 25, HEAT = 14, COOL = 13;
const uint8_t PINS[] = {HUM, FANS, PUMP, HOTFANS, HEAT, COOL};

const uint32_t GAP_MS = 45000, ON_MS = 5000, PUMP_MS = 500;
const uint32_t LEAD_MS = 2000, RUNON_MS = 60000;

bool aborted = false;

void allOff() { for (uint8_t p : PINS) digitalWrite(p, LOW); }

// Waits ms; returns false (all OFF) if 0 is received.
bool hold(uint32_t ms) {
  uint32_t t0 = millis();
  while (!aborted && millis() - t0 < ms) {
    if (Serial.available() && Serial.read() == '0') { aborted = true; allOff(); }
    delay(2);
  }
  return !aborted;
}

bool pulse(const char *name, uint8_t pin, uint32_t ms) {
  Serial.printf("%s -> ON for %.1f s\n", name, ms / 1000.0);
  digitalWrite(pin, HIGH);
  bool ok = hold(ms);
  digitalWrite(pin, LOW);
  if (ok) Serial.printf("%s -> OFF\n", name);
  return ok;
}

bool gap() {
  Serial.println("Waiting 45 s...");
  return hold(GAP_MS);
}

void runSequence() {
  if (!pulse("CH1 humidifier", HUM, ON_MS) || !gap()) return;
  if (!pulse("CH2 pump", PUMP, PUMP_MS) || !gap()) return;
  if (!pulse("CH3 chamber fans", FANS, ON_MS) || !gap()) return;
  if (!pulse("CH4 cooler fans", HOTFANS, ON_MS) || !gap()) return;

  Serial.println("CH4 fans ON for the Peltier steps");
  digitalWrite(HOTFANS, HIGH);
  if (!hold(LEAD_MS)) return;
  if (!pulse("CH6 Peltier C+D (heating)", HEAT, ON_MS) || !gap()) return;
  if (!pulse("CH7 Peltier A+B (cooling)", COOL, ON_MS)) return;
  Serial.println("Cooler fans run on for 60 s...");
  if (!hold(RUNON_MS)) return;
  digitalWrite(HOTFANS, LOW);
  Serial.println("=== TEST FINISHED, all OFF ===");
}

void setup() {
  for (uint8_t p : PINS) { digitalWrite(p, LOW); pinMode(p, OUTPUT); digitalWrite(p, LOW); }
  Serial.begin(115200);
  delay(500);
  Serial.println("\n=== RELAY SEQUENCE TEST: all OFF. G = start, 0 = stop ===");
}

void loop() {
  if (!Serial.available()) return;
  char c = Serial.read();
  if (c == 'G' || c == 'g') {
    aborted = false;
    runSequence();
    allOff();
    if (aborted) Serial.println("STOPPED, all OFF");
  }
}
