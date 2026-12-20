// Claude_Wiring_Test_Sensor_PinCheck.ino
// Diagnostic for the SENSOR ESP32. Prints the raw level on each data pin once a second.
//
// Pins: GPIO27 (DHT11 #1), GPIO32 (DHT11 #2), GPIO33 (DS18B20 bus), GPIO36 (MH-Z14A PWM), GPIO34 (soil AO).
//
// How to read it:
//  - Each digital pin is switched to INPUT_PULLUP for the test, so an unconnected wire reads HIGH.
//  - A data wire that reads LOW all the time is shorted to GND, or the sensor is pulling it down.
//  - DS18B20 bus (GPIO33): it should read HIGH when idle, because of the 4.7k pull-up to 3V3.
//    LOW or stuck means the pull-up is missing or the bus is shorted.
//  - DHT11 pins and MH-Z14A PWM (GPIO36): these should change over time while the sensor works.
//    A pin that never changes is not getting signal from the sensor.
//  - GPIO36 is an input-only pin, so INPUT_PULLUP is not available there. It reads with a plain INPUT.
//  - Soil AO (GPIO34) is analog, so it is shown as a raw number.
//
// Serial at 115200. No libraries needed.

const int PIN_DHT1    = 27;
const int PIN_DHT2    = 32;
const int PIN_DS18B20 = 33;
const int PIN_CO2_PWM = 36;
const int PIN_SOIL_AO = 34;

void sampleFor(int pin, const char* name, bool pullup) {
  if (pullup) pinMode(pin, INPUT_PULLUP);
  else pinMode(pin, INPUT);

  int highs = 0, lows = 0;
  unsigned long t0 = millis();
  while (millis() - t0 < 1000) {
    if (digitalRead(pin)) highs++; else lows++;
    delayMicroseconds(200);
  }
  Serial.printf("%-22s GPIO%-2d  HIGH %5d  LOW %5d  -> %s\n",
                name, pin, highs, lows,
                (highs == 0) ? "always LOW (shorted to GND or pulled down)"
                : (lows == 0) ? "always HIGH (no signal from sensor, or pull-up only)"
                : "changing (signal present)");
}

void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println();
  Serial.println("=== Sensor ESP32 pin check (Claude_Wiring_Test_Sensor_PinCheck) ===");
  Serial.println("Each line samples the pin for 1 s.");
}

void loop() {
  sampleFor(PIN_DHT1,    "DHT11 #1 DATA",    true);
  sampleFor(PIN_DHT2,    "DHT11 #2 DATA",    true);
  sampleFor(PIN_DS18B20, "DS18B20 bus",      true);
  sampleFor(PIN_CO2_PWM, "MH-Z14A PWM",      false);

  int soil = analogRead(PIN_SOIL_AO);
  Serial.printf("%-22s GPIO%-2d  raw %d\n", "Soil AO", PIN_SOIL_AO, soil);
  Serial.println("----");
}
