/*
  ============================================================================
  Humidifier control code  -  FYP Mushroom Chamber, sensor controller (sensor ESP32)
  ============================================================================
  Hardware : NodeMCU-32S (sensor ESP32), esp32 Arduino core 2.0.17
  Library  : Adafruit DHT sensor library (+ Adafruit Unified Sensor)
  Step     : actuator step 3 (plan.md). Humidifier on relay CH1, driven by the
             DHT22 air humidity. Written 17 Dec 2026. NOT yet compiled or uploaded.
  Purpose  : hold the chamber air at 85-90 % RH with the USB float humidifier.
             The DHT22 module is copied unchanged from automatic_control_code.
             After the bench test, the HUMIDIFIER CONTROL MODULE replaces the
             humidifier part of automatic_control_code (setHum and its rule).

  Pin map (sensor ESP32)
    DHT22       : DATA GPIO27, VCC 3V3, GND (module board has the pull-up)
    Relay IN1   : GPIO18 -> CH1 humidifier (active HIGH, jumper on HIGH)
    Relay IN2-6 : GPIO19, 23, 25, 13, 14 are held LOW (OFF) by this sketch,
                  so no other load can switch during the humidifier test.
    Relay DC+ / DC- : 5 V buck + / GND. ESP32 on USB (never USB and VIN together).
    Load        : buck +5 V -> [F 2 A] -> COM1, NO1 -> humidifier +, humidifier - -> GND
                  100 uF / 16 V electrolytic across the humidifier + / - (at the device).

  Control rule (all in the CONTROL SETTINGS block below)
    ON   when RH < 85 %             (and at least 30 s since it went OFF)
    OFF  when RH >= 90 %            (and at least 30 s since it went ON)
    OFF  at once when RH >= 95 %    (overshoot guard, no minimum-on wait)
    OFF  at once when the DHT22 reads ERR (3 failed readings in a row)
    Max-on safety: after 15 min of continuous misting the humidifier is
      stopped and rests 5 min (RH never reached 90 %: box open, water low,
      fans running, or sensor wrong). After 3 such stops in a row without
      RH reaching 90 %, it locks OFF (fault) until the HR command is sent.
      The max-on limit also applies to H1 in manual mode.
    All relays OFF at boot, before Serial starts.

  Serial Monitor 115200 baud. Every 5 s:
    ALL,airT=21.4,rh=83.2
    CTRL,mode=AUTO,hum=1,humWhy=RH<85,humOnS=12,rest=0,trips=0,fault=0
  On every switch, one event line, e.g.  HUM,ON,why=RH<85,rh=84.6,t=125
  Commands (type in the Serial Monitor, then Enter):
    H1 / H0  humidifier on / off (switches to MANUAL mode)
    A        back to automatic control
    HR       clear the max-on fault and the rest timer (mode unchanged)
  The board starts in AUTO. Send H0 first if the humidifier must stay off.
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

// ======================= HUMIDIFIER CONTROL MODULE ==========================
// ---- relay pins and polarity ----
const uint8_t RELAY_HUMIDIFIER_PIN = 18;                    // CH1
const uint8_t RELAY_OTHER_PINS[]   = {19, 23, 25, 13, 14};  // CH2-CH6, held OFF here
const bool    RELAY_ACTIVE_LOW     = false;  // jumpers on HIGH: relay ON when the input is HIGH

// ---- CONTROL SETTINGS (change the targets here) ----
const float    RH_HUM_ON_PCT       = 85.0;    // humidifier ON below this
const float    RH_HUM_OFF_PCT      = 90.0;    // humidifier OFF at/above this
const float    RH_HUM_HARD_OFF_PCT = 95.0;    // OFF at once at/above this (overshoot)
const uint32_t HUM_MIN_ON_MS       = 30000;   // at least 30 s ON before a normal OFF
const uint32_t HUM_MIN_OFF_MS      = 30000;   // at least 30 s OFF before the next ON
const uint32_t HUM_MAX_ON_MS       = 900000;  // 15 min continuous misting -> forced stop
const uint32_t HUM_REST_MS         = 300000;  // 5 min rest after a max-on stop
const uint8_t  HUM_MAX_TRIPS       = 3;       // max-on stops in a row -> fault, needs HR
const uint32_t CONTROL_INTERVAL_MS = 1000;    // control decision once per second

// ---- results / state ----
bool        humOn      = false;
bool        manualMode = false;
bool        humFault   = false;     // latched after HUM_MAX_TRIPS max-on stops
bool        humResting = false;     // in the rest period after a max-on stop
uint8_t     humTrips   = 0;
const char *humWhy     = "BOOT";

// ---- internal ----
static uint32_t ctrlLast = 0, humChanged = 0, humRestStart = 0;

static void relayWrite(uint8_t pin, bool on) {
  digitalWrite(pin, (on ^ RELAY_ACTIVE_LOW) ? HIGH : LOW);
}

void humBegin() {
  relayWrite(RELAY_HUMIDIFIER_PIN, false);    // set the OFF level first (no click at boot)
  pinMode(RELAY_HUMIDIFIER_PIN, OUTPUT);
  relayWrite(RELAY_HUMIDIFIER_PIN, false);
  for (uint8_t i = 0; i < sizeof(RELAY_OTHER_PINS); i++) {
    relayWrite(RELAY_OTHER_PINS[i], false);
    pinMode(RELAY_OTHER_PINS[i], OUTPUT);
    relayWrite(RELAY_OTHER_PINS[i], false);
  }
  humChanged = millis() - HUM_MIN_OFF_MS;     // first ON allowed at once
}

// Switch the relay and print one event line (used for the test graph).
static void humSwitch(bool on, uint32_t now, const char *why) {
  humOn = on; humChanged = now; humWhy = why;
  relayWrite(RELAY_HUMIDIFIER_PIN, on);
  Serial.printf("HUM,%s,why=%s,", on ? "ON" : "OFF", why);
  if (dhtSensorOk) Serial.printf("rh=%.1f,", airHumidityPct); else Serial.print("rh=ERR,");
  Serial.printf("t=%lu\n", (unsigned long)(now / 1000));
}

// Call every loop(). The max-on limit runs in AUTO and MANUAL mode.
void humUpdate() {
  uint32_t now = millis();

  // ---- max-on safety limit ----
  if (humOn && now - humChanged >= HUM_MAX_ON_MS) {
    humTrips++;
    humResting = true; humRestStart = now;
    if (humTrips >= HUM_MAX_TRIPS) humFault = true;
    humSwitch(false, now, humFault ? "MAXON_FAULT" : "MAXON");
    if (humFault) Serial.println("HUM,FAULT,check water level, lid and fans, then send HR");
  }
  if (humResting && now - humRestStart >= HUM_REST_MS) humResting = false;

  if (manualMode) return;
  if (now - ctrlLast < CONTROL_INTERVAL_MS) return;
  ctrlLast = now;

  // ---- sensor ERR: off at once ----
  if (!dhtSensorOk) {
    if (humOn) humSwitch(false, now, "SENSOR_ERR");
    return;
  }

  float rh = airHumidityPct;
  if (rh >= RH_HUM_OFF_PCT) humTrips = 0;     // target reached: misting works

  if (humOn) {
    if (rh >= RH_HUM_HARD_OFF_PCT)
      humSwitch(false, now, "RH>=95");
    else if (rh >= RH_HUM_OFF_PCT && now - humChanged >= HUM_MIN_ON_MS)
      humSwitch(false, now, "RH>=90");
  } else if (rh < RH_HUM_ON_PCT && !humFault && !humResting &&
             now - humChanged >= HUM_MIN_OFF_MS) {
    humSwitch(true, now, "RH<85");
  }
}

// Serial commands (see header). Same scheme as automatic_control_code.
void humSerialCommands() {
  static char buf[8]; static uint8_t len = 0;
  while (Serial.available()) {
    char c = Serial.read();
    if (c != '\n' && c != '\r') { if (len < sizeof(buf) - 1) buf[len++] = toupper(c); continue; }
    if (len == 0) continue;
    buf[len] = 0; len = 0;
    uint32_t now = millis();
    if (!strcmp(buf, "A"))  { manualMode = false; Serial.println("MODE,AUTO"); continue; }
    if (!strcmp(buf, "HR")) {
      humFault = false; humResting = false; humTrips = 0;
      Serial.println("HUM,FAULT_CLEARED"); continue;
    }
    if (!strcmp(buf, "H1")) {
      manualMode = true;
      if (humFault) Serial.println("HUM,FAULT,send HR first");
      else if (!humOn) humSwitch(true, now, "MANUAL");
    }
    else if (!strcmp(buf, "H0")) {
      manualMode = true;
      if (humOn) humSwitch(false, now, "MANUAL");
    }
    else { Serial.printf("CMD,unknown=%s\n", buf); continue; }
    Serial.printf("MODE,MANUAL,cmd=%s\n", buf);
  }
}
// ===================== END OF HUMIDIFIER CONTROL MODULE =====================

// ---------------------------------------------------------------------------
// Main program
// ---------------------------------------------------------------------------
const uint32_t SUMMARY_INTERVAL_MS = 5000;
static uint32_t lastSummary = 0;

void setup() {
  humBegin();                  // relays OFF first, before anything else
  Serial.begin(115200);
  delay(500);
  Serial.println();
  Serial.println("=== FYP sensor board: humidifier control (step 3) ===");
  Serial.printf("Humidifier ON below %.0f %% RH, OFF at %.0f %% RH. Send H0 to hold it off.\n",
                RH_HUM_ON_PCT, RH_HUM_OFF_PCT);
  dhtBegin();
}

void loop() {
  dhtUpdate();
  humSerialCommands();
  humUpdate();

  uint32_t now = millis();
  if (now - lastSummary < SUMMARY_INTERVAL_MS) return;
  lastSummary = now;

  if (dhtSensorOk) Serial.printf("ALL,airT=%.1f,rh=%.1f\n", airTemperatureC, airHumidityPct);
  else Serial.println("ALL,airT=ERR,rh=ERR");
  Serial.printf("CTRL,mode=%s,hum=%d,humWhy=%s,humOnS=%lu,rest=%d,trips=%d,fault=%d\n",
                manualMode ? "MANUAL" : "AUTO", humOn, humWhy,
                humOn ? (unsigned long)((now - humChanged) / 1000) : 0UL,
                humResting, humTrips, humFault);
}
