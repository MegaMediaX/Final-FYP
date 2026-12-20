/*
  ============================================================================
  Code of humidity sensor (DHT22)  -  FYP Mushroom Chamber, sensor controller
  ============================================================================
  Hardware : NodeMCU-32S (sensor ESP32), esp32 Arduino core 2.0.17
  Sensor   : DHT22 / AM2302 (air temperature + relative humidity)
  Library  : "DHT sensor library" by Adafruit (+ "Adafruit Unified Sensor")
  Wiring   : DHT22 VCC (+)  -> 3V3
             DHT22 DATA (S) -> GPIO27 (P27)
             DHT22 GND (-)  -> GND
             10 kOhm pull-up DATA -> 3V3 (only for a bare 4-pin sensor;
             3-pin modules already have it on the board)
  Shares the board with: DS18B20 probes (GPIO33) and soil sensor (GPIO26/34).
  Tested 10 Dec 2026: room 20.3 C / 58 % RH, breath test 100 % RH, recovery OK.

  HOW TO USE IN THE MAIN PROJECT
    1. Copy the "DHT22 SENSOR MODULE" block into the main program.
    2. Call dhtBegin() once in setup().
    3. Call dhtUpdate() in every loop() pass (non-blocking, no delay()).
    4. Use the results:
         airTemperatureC   -> air temperature in C   (NAN if no valid reading)
         airHumidityPct    -> relative humidity in % (NAN if no valid reading)
         dhtSensorOk       -> true / false
  ============================================================================
*/
#include <DHT.h>

// ========================== DHT22 SENSOR MODULE =============================
// ---- configuration ----
const uint8_t  DHT_PIN              = 27;
#define        DHT_TYPE               DHT22     // change to DHT11 if a DHT11 is fitted
const uint32_t DHT_READ_INTERVAL_MS = 5000;     // DHT22 needs >= 2 s between reads
const uint8_t  DHT_MAX_FAILS        = 3;        // consecutive failures before fault

// ---- results ----
float airTemperatureC = NAN;
float airHumidityPct  = NAN;
bool  dhtSensorOk     = false;

// ---- internal ----
DHT dht(DHT_PIN, DHT_TYPE);
static uint32_t dhtLastRead  = 0;
static bool     dhtFirstRead = true;
static uint8_t  dhtFailCount = 0;

void dhtBegin() {
  dht.begin();
  dhtLastRead = millis();            // first reading after 2 s (sensor start-up time)
}

// Call every loop(). Returns true when a new reading has been attempted.
bool dhtUpdate() {
  uint32_t now = millis();
  uint32_t wait = dhtFirstRead ? 2000 : DHT_READ_INTERVAL_MS;
  if (now - dhtLastRead < wait) return false;
  dhtLastRead = now;
  dhtFirstRead = false;

  float h = dht.readHumidity();
  float t = dht.readTemperature();   // Celsius

  bool valid = !isnan(h) && !isnan(t) && h >= 0 && h <= 100 && t > -40 && t < 80;
  if (valid) {
    airTemperatureC = t;
    airHumidityPct  = h;
    dhtFailCount    = 0;
    dhtSensorOk     = true;
  } else if (++dhtFailCount >= DHT_MAX_FAILS) {
    airTemperatureC = NAN;
    airHumidityPct  = NAN;
    dhtSensorOk     = false;
  }
  return true;
}
// ======================== END OF DHT22 SENSOR MODULE ========================


// ---------------------------------------------------------------------------
// Stand-alone use: one line per reading, e.g.  DHT22,temp=21.4,humidity=63.2
// ---------------------------------------------------------------------------
void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println("DHT22 sensor (GPIO27) started");
  dhtBegin();
}

void loop() {
  if (dhtUpdate()) {
    if (dhtSensorOk) {
      Serial.printf("DHT22,temp=%.1f,humidity=%.1f\n", airTemperatureC, airHumidityPct);
    } else {
      Serial.println("DHT22,ERROR=no valid reading (check DATA on GPIO27, VCC 3V3, GND, pull-up)");
    }
  }
}
