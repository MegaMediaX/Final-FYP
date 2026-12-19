/*
  fyp_iot_client - sensor board with automatic control and a link to the laptop server.
  NEW sketch for 20-iot. NOT flashed and NOT run on any board. It would REPLACE
  automatic_control_code.ino on the sensor ESP32, so keep that file as the fallback.

  Core 1 (loop): sensors, control rules (fyp_core.h), relays, serial. Never touches the network.
  Core 0 (netTask): Wi-Fi and one signed POST every 2 s. Never touches a relay.
  Board: NodeMCU-32S, esp32 core 2.0.17. Libraries: OneWire, DallasTemperature, DHT sensor library.
  Pins are the same as automatic_control_code.ino. Copy secrets.h.example to secrets.h first.

  Serial 115200: ALL,... and CTRL,... every 5 s as before. Commands (ignored in AUTO except M):
    M manual  A auto  F1 F0 H1 H0 C1 C0  P or P<1-30> pump pulse  P0 pump off
*/
#include <DHT.h>
#include <DallasTemperature.h>
#include <HTTPClient.h>
#include <OneWire.h>
#include <Preferences.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <esp_timer.h>
#include <mbedtls/version.h>
#if MBEDTLS_VERSION_MAJOR >= 4  // esp32 core 4.x: mbedtls_md_hmac is gone, HMAC is in the PSA API
#include <psa/crypto.h>
#else
#include <mbedtls/md.h>
#endif
#include <stdarg.h>
#include "fyp_core.h"
#include "secrets.h"

const uint8_t PIN_DS = 33, PIN_DHT = 27, PIN_SOIL_PWR = 26, PIN_SOIL[2] = {34, 35};
const int PIN_CO2_RX = 16, PIN_CO2_TX = 17;
const uint8_t PIN_HUM = 18, PIN_FAN = 23, PIN_PUMP = 19, PIN_COOL = 25;  // relays, active HIGH
const int SOIL_DRY_RAW = 4095, SOIL_WET_RAW[2] = {1331, 1734}, SOIL_FAULT_RAW = 50;
const uint32_t SENSOR_MS = 5000, SOIL_MS = 60000, CO2_WARMUP_MS = 180000;
#ifndef DEVICE_ID
#define DEVICE_ID "board1"  // hosted server only: the id given to admin.py add-device
#endif
#ifndef SERVER_CA
#define SERVER_CA ""  // needed for an https:// SERVER_URL: the root certificate of the server's chain
#endif
#ifndef SYNC_MS
#define SYNC_MS 2000
#endif

struct Readings {
  float t1 = NAN, t2 = NAN, tavg = NAN, airT = NAN, rh = NAN;
  int soil1 = -1, soil2 = -1, soil = -1, co2 = -1;
  bool warm = true;
};

// Everything both cores use is in this block and is only touched while holding `lock`.
struct Snapshot {
  Readings r;
  fyp::Setpoints sp;
  bool fan = false, hum = false, cool = false, pump = false, manual = false, blocked = false;
  const char *fanWhy = "-";
  uint32_t manualLeft = 0, takenMs = 0, seq = 0;
};
struct Ack { uint32_t id; char result[16]; };
static portMUX_TYPE lock = portMUX_INITIALIZER_UNLOCKED;
static Snapshot shared;
static Ack acks[8];
static int ackCount = 0;
static char inbox[1024];
static volatile bool inboxFull = false;

static fyp::Controller ctl;  // loop() only
static Readings now_;        // loop() only
static uint32_t lastCmdId = 0, bootCount = 0;
static OneWire oneWire(PIN_DS);
static DallasTemperature ds(&oneWire);
static DHT dht(PIN_DHT, DHT22);
static HardwareSerial co2Serial(2);
static Preferences prefs;
static esp_timer_handle_t pumpOff;  // switches the pump off even if loop() stops

// ---------------------------------------------------------------- sensors
static float dsValue(uint8_t index) {
  float t = ds.getTempCByIndex(index);
  return (t == DEVICE_DISCONNECTED_C || t == 85.0f || t < -55 || t > 125) ? NAN : t;
}

static void readDs() {  // read the last conversion, then start the next one
  now_.t1 = dsValue(0);
  now_.t2 = dsValue(1);
  int n = (!isnan(now_.t1)) + (!isnan(now_.t2));
  now_.tavg = n ? ((isnan(now_.t1) ? 0 : now_.t1) + (isnan(now_.t2) ? 0 : now_.t2)) / n : NAN;
  if (!n) { ds.begin(); ds.setWaitForConversion(false); }
  ds.requestTemperatures();
}

static void readDht() {
  static uint8_t fails = 0;
  float h = dht.readHumidity(), t = dht.readTemperature();
  if (!isnan(h) && !isnan(t) && h >= 0 && h <= 100 && t > -40 && t < 80) { now_.airT = t; now_.rh = h; fails = 0; }
  else if (++fails >= 3) { fails = 3; now_.airT = now_.rh = NAN; }
}

static void readSoil() {
  digitalWrite(PIN_SOIL_PWR, HIGH);
  delay(150);
  int pct[2], sum = 0, valid = 0;
  for (int p = 0; p < 2; p++) {
    long raw = 0;
    for (int i = 0; i < 10; i++) raw += analogRead(PIN_SOIL[p]);
    raw /= 10;
    pct[p] = raw < SOIL_FAULT_RAW
                 ? -1 : (int)constrain((SOIL_DRY_RAW - raw) * 100L / (SOIL_DRY_RAW - SOIL_WET_RAW[p]), 0L, 100L);
    if (pct[p] >= 0) { sum += pct[p]; valid++; }
  }
  digitalWrite(PIN_SOIL_PWR, LOW);
  now_.soil1 = pct[0];
  now_.soil2 = pct[1];
  now_.soil = valid ? (sum + valid / 2) / valid : -1;
}

static void readCo2() {  // MH-Z14A; the sensor answers in about 10 ms
  static uint8_t fails = 0;
  const uint8_t request[9] = {0xFF, 0x01, 0x86, 0, 0, 0, 0, 0, 0x79};
  uint8_t reply[9];
  while (co2Serial.available()) co2Serial.read();
  co2Serial.write(request, 9);
  size_t got = co2Serial.readBytes(reply, 9);
  uint8_t check = 0;
  for (int i = 1; i < 8; i++) check += reply[i];
  int ppm = reply[2] * 256 + reply[3];
  if (got == 9 && reply[0] == 0xFF && reply[1] == 0x86 && (uint8_t)(~check + 1) == reply[8] && ppm <= 10000) {
    now_.co2 = ppm;
    fails = 0;
  } else if (++fails >= 3) { fails = 3; now_.co2 = -1; }
}

static fyp::Inputs inputs() {
  fyp::Inputs in;
  in.airT = now_.airT; in.rh = now_.rh; in.tavg = now_.tavg;
  in.co2 = now_.co2; in.co2Warm = now_.warm; in.soil = now_.soil;
  return in;
}

static uint32_t uptimeS() { return (uint32_t)(esp_timer_get_time() / 1000000); }  // no 49-day wrap

static void forcePumpOff(void *) { digitalWrite(PIN_PUMP, LOW); }

static void writeRelays() {
  static bool pumping = false;
  if (ctl.pump != pumping) {  // the longest pulse the rules allow, plus a margin
    pumping = ctl.pump;
    esp_timer_stop(pumpOff);
    if (pumping) esp_timer_start_once(pumpOff, (fyp::PUMP_MAX_S + 2) * 1000000ULL);
  }
  digitalWrite(PIN_FAN, ctl.fan);
  digitalWrite(PIN_HUM, ctl.hum);
  digitalWrite(PIN_COOL, ctl.cool);
  digitalWrite(PIN_PUMP, ctl.pump);
}

// ---------------------------------------------------------------- commands (loop() only)
static void pushAck(uint32_t id, const char *result) {
  portENTER_CRITICAL(&lock);
  if (ackCount == 8) { memmove(acks, acks + 1, 7 * sizeof(Ack)); ackCount = 7; }
  acks[ackCount].id = id;
  strncpy(acks[ackCount].result, result, sizeof(acks[0].result) - 1);
  acks[ackCount].result[sizeof(acks[0].result) - 1] = 0;
  ackCount++;
  portEXIT_CRITICAL(&lock);
}

static void saveSetpoints() {
  prefs.putBytes("sp", &ctl.sp, sizeof(ctl.sp));
  Serial.println("NET,setpoints_saved");
}

static void handleReply(char *text) {  // already signature-checked
  ctl.linkOk(millis());
  char *rest = nullptr;
  for (char *line = strtok_r(text, "\n", &rest); line; line = strtok_r(nullptr, "\n", &rest)) {
    if (!strncmp(line, "sp=", 3) && REMOTE_COMMANDS) {
      fyp::Setpoints before = ctl.sp;
      if (fyp::parseSetpoints(line + 3, ctl.sp) && memcmp(&before, &ctl.sp, sizeof(before))) saveSetpoints();
    } else if (!strncmp(line, "cmd=", 4)) {
      fyp::Command cmd;
      if (!fyp::parseCommand(line + 4, cmd) || cmd.id <= lastCmdId) continue;
      lastCmdId = cmd.id;
      if (!strcmp(cmd.target, "pump") && !ctl.pump) readSoil();  // decide on a fresh reading
      const char *result = REMOTE_COMMANDS
                               ? ctl.command(millis(), cmd.target, cmd.action, cmd.number, inputs()) : "disabled";
      pushAck(cmd.id, result);
      Serial.printf("NET,cmd=%s,%s,%ld,result=%s\n", cmd.target, cmd.action, (long)cmd.number, result);
    }
  }
}

static void serialCommands() {
  static char buf[8];
  static uint8_t len = 0;
  while (Serial.available()) {
    char c = Serial.read();
    if (c != '\n' && c != '\r') {
      if (len < sizeof(buf)) buf[len++] = toupper((unsigned char)c);
      continue;
    }
    if (len == 0 || len >= sizeof(buf)) { len = 0; continue; }  // over-long lines are dropped
    buf[len] = 0;
    len = 0;
    uint32_t t = millis();
    const char *result = "unknown";
    if (!strcmp(buf, "M")) { ctl.toManual(t, fyp::MANUAL_MAX_S, false); result = "ok"; }
    else if (!strcmp(buf, "A")) result = ctl.command(t, "mode", "auto", 0, inputs());
    else if (strlen(buf) == 2 && strchr("FHC", buf[0]) && strchr("01", buf[1])) {
      const char *target = buf[0] == 'F' ? "fan" : buf[0] == 'H' ? "hum" : "cool";
      result = ctl.command(t, target, buf[1] == '1' ? "on" : "off", 0, inputs());
    } else if (!strcmp(buf, "P0")) result = ctl.command(t, "pump", "off", 0, inputs());
    else if (buf[0] == 'P') result = ctl.command(t, "pump", "pulse", buf[1] ? atol(buf + 1) : 5, inputs());
    Serial.printf("CMD,%s=%s\n", buf, result);
  }
}

// ---------------------------------------------------------------- network task (core 0)
static void num(char *out, size_t size, float v, int decimals) {
  if (isnan(v)) strlcpy(out, "null", size);
  else snprintf(out, size, "%.*f", decimals, v);
}
static void integer(char *out, size_t size, int v) {
  if (v < 0) strlcpy(out, "null", size);
  else snprintf(out, size, "%d", v);
}
static const char *tf(bool v) { return v ? "true" : "false"; }

static const char *resetName() {
  switch (esp_reset_reason()) {
    case ESP_RST_POWERON: return "POWERON";
    case ESP_RST_EXT: return "EXT";
    case ESP_RST_SW: return "SW";
    case ESP_RST_PANIC: return "PANIC";
    case ESP_RST_INT_WDT: return "INT_WDT";
    case ESP_RST_TASK_WDT: return "TASK_WDT";
    case ESP_RST_WDT: return "WDT";
    case ESP_RST_BROWNOUT: return "BROWNOUT";
    default: return "UNKNOWN";
  }
}

// snprintf into the end of a buffer; returns false once it no longer fits.
static bool add(char *buf, size_t size, size_t &used, const char *fmt, ...) {
  va_list args;
  va_start(args, fmt);
  int n = vsnprintf(buf + used, size - used, fmt, args);
  va_end(args);
  if (n < 0 || (size_t)n >= size - used) return false;
  used += n;
  return true;
}

static size_t buildBody(char *out, size_t size, const Snapshot &s, const Ack *sent, int sentCount) {
  const char *names[9] = {"t1", "t2", "tavg", "airT", "rh", "soil1", "soil2", "soil", "co2"};
  char v[9][12];
  const Readings &r = s.r;
  num(v[0], 12, r.t1, 2); num(v[1], 12, r.t2, 2); num(v[2], 12, r.tavg, 2);
  num(v[3], 12, r.airT, 1); num(v[4], 12, r.rh, 1);
  integer(v[5], 12, r.soil1); integer(v[6], 12, r.soil2); integer(v[7], 12, r.soil); integer(v[8], 12, r.co2);
  float temp = isnan(r.airT) ? r.tavg : r.airT;
  float age = (millis() - s.takenMs) / 1000.0f;
  uint32_t up = uptimeS();
  char tempText[12];
  num(tempText, 12, temp, 2);

  size_t used = 0;
  bool ok = add(out, size, used,
      "{\"proto\":\"fyp-iot/1\",\"status\":{\"schema\":\"fyp-sensor-status/1\",\"source\":\"board\","
      "\"device\":{\"uptime_s\":%u,\"boot_count\":%u,\"reset_reason\":\"%s\",\"heap_free\":%u,"
      "\"fw\":\"fyp-iot-1\"},\"net\":{\"mode\":\"STA\",\"rssi_dbm\":%d},"
      "\"sample\":{\"seq\":%u,\"age_s\":%.1f,\"stale\":%s,\"time\":null},\"sensors\":{",
      (unsigned)up, (unsigned)bootCount, resetName(), (unsigned)ESP.getFreeHeap(), (int)min(0, (int)WiFi.RSSI()),
      (unsigned)s.seq, age, tf(age > 15 || s.seq == 0));
  for (int i = 0; i < 9; i++) ok = ok && add(out, size, used, "\"%s\":%s,", names[i], v[i]);
  ok = ok && add(out, size, used, "\"co2warm\":%s},\"sensor_err\":[", tf(r.warm));
  int errors = 0;
  for (int i = 0; i < 9; i++)
    if (!strcmp(v[i], "null")) ok = ok && add(out, size, used, "%s\"%s\"", errors++ ? "," : "", names[i]);
  ok = ok && add(out, size, used,
      "],\"control\":{\"mode\":\"%s\",\"fan\":%s,\"hum\":%s,\"cool\":%s,\"pump\":%s,\"pump_blocked\":%s,"
      "\"fanWhy\":\"%s\",\"temp_ctrl\":%s,\"temp_src\":%s},\"alerts\":[",
      s.manual ? "MANUAL" : "AUTO", tf(s.fan), tf(s.hum), tf(s.cool), tf(s.pump), tf(s.blocked), s.fanWhy,
      tempText, isnan(temp) ? "null" : isnan(r.airT) ? "\"tavg\"" : "\"airT\"");

  const struct { bool on; const char *code, *level; } alerts[] = {
      {up < 600, "REBOOTED",
       (!strcmp(resetName(), "POWERON") || !strcmp(resetName(), "SW") || !strcmp(resetName(), "EXT")) ? "warn" : "alarm"},
      {s.blocked, "PUMP_BLOCKED", "alarm"},
      {s.manual, "MANUAL_MODE", "alarm"},
      {errors > 0, "SENSOR_ERR", "warn"},
      {r.warm, "CO2_WARMUP", "info"},
      {!r.warm && r.co2 > 1000, "CO2_HIGH", "warn"},
      {!isnan(temp) && temp > 25, "T_HIGH", "warn"},
      {!isnan(temp) && temp < 18, "T_LOW", "warn"},
      {!isnan(r.rh) && r.rh > 90, "RH_HIGH", "info"},
      {!isnan(r.rh) && r.rh < 85, "RH_LOW", "info"}};
  int count = 0;
  for (const auto &a : alerts)
    if (a.on) ok = ok && add(out, size, used, "%s{\"code\":\"%s\",\"level\":\"%s\"}", count++ ? "," : "",
                             a.code, a.level);

  ok = ok && add(out, size, used, "]},\"setpoints\":{");
  for (int i = 0; i < fyp::SP_COUNT; i++)
    ok = ok && add(out, size, used, "%s\"%s\":%d", i ? "," : "", fyp::SP_FIELDS[i].name,
                   (int)(s.sp.*(fyp::SP_FIELDS[i].ptr)));
  ok = ok && add(out, size, used, "},\"manual_left_s\":%u,\"remote\":%s,\"acks\":[",
                 (unsigned)s.manualLeft, tf(REMOTE_COMMANDS));
  for (int i = 0; i < sentCount; i++)
    ok = ok && add(out, size, used, "%s{\"id\":%u,\"result\":\"%s\"}", i ? "," : "", (unsigned)sent[i].id,
                   sent[i].result);
  ok = ok && add(out, size, used, "]}");
  return ok ? used : 0;
}

static bool hmacSha256(const uint8_t *data, size_t length, uint8_t mac[32]) {
#if MBEDTLS_VERSION_MAJOR >= 4
  if (psa_crypto_init() != PSA_SUCCESS) return false;  // does nothing if already done
  psa_key_attributes_t attributes = PSA_KEY_ATTRIBUTES_INIT;
  psa_set_key_type(&attributes, PSA_KEY_TYPE_HMAC);
  psa_set_key_usage_flags(&attributes, PSA_KEY_USAGE_SIGN_MESSAGE);
  psa_set_key_algorithm(&attributes, PSA_ALG_HMAC(PSA_ALG_SHA_256));
  psa_key_id_t key;
  if (psa_import_key(&attributes, (const uint8_t *)DEVICE_KEY, strlen(DEVICE_KEY), &key) != PSA_SUCCESS) return false;
  size_t written = 0;
  psa_status_t status =
      psa_mac_compute(key, PSA_ALG_HMAC(PSA_ALG_SHA_256), data, length, mac, 32, &written);
  psa_destroy_key(key);
  return status == PSA_SUCCESS && written == 32;
#else
  return mbedtls_md_hmac(mbedtls_md_info_from_type(MBEDTLS_MD_SHA256), (const uint8_t *)DEVICE_KEY,
                         strlen(DEVICE_KEY), data, length, mac) == 0;
#endif
}

static String signature(const char *kind, const char *boot, uint32_t counter, const char *data) {
  static char message[2100];
  int n = snprintf(message, sizeof(message), "%s\n%s\n%u\n%s", kind, boot, (unsigned)counter, data);
  if (n < 0 || (size_t)n >= sizeof(message)) return String();
  uint8_t mac[32];
  if (!hmacSha256((const uint8_t *)message, n, mac)) return String();
  char hex[65];
  for (int i = 0; i < 32; i++) snprintf(hex + 2 * i, 3, "%02x", mac[i]);
  return String(hex);
}

static bool sameSignature(const String &a, const String &b) {
  if (a.length() != 64 || b.length() != 64) return false;
  uint8_t diff = 0;
  for (int i = 0; i < 64; i++) diff |= a[i] ^ b[i];
  return diff == 0;
}

static void syncOnce(HTTPClient &http, WiFiClient &client, const char *boot, uint32_t counter) {
  static char body[2000];
  Snapshot s;
  Ack sent[8];
  int sentCount;
  portENTER_CRITICAL(&lock);
  s = shared;
  sentCount = ackCount;
  memcpy(sent, acks, sizeof(acks));
  portEXIT_CRITICAL(&lock);
  size_t length = buildBody(body, sizeof(body), s, sent, sentCount);
  if (!length) return;

  http.setReuse(true);  // keeps one TLS connection open instead of a handshake per call
  http.setConnectTimeout(5000);
  http.setTimeout(5000);
  if (!http.begin(client, String(SERVER_URL) + "/api/v1/device/sync")) return;
  const char *wanted[] = {"X-FYP-Signature"};
  http.collectHeaders(wanted, 1);
  http.addHeader("Content-Type", "application/json");
  http.addHeader("X-FYP-Device", DEVICE_ID);
  http.addHeader("X-FYP-Boot", boot);
  http.addHeader("X-FYP-Counter", String(counter));
  http.addHeader("X-FYP-Signature", signature("req", boot, counter, body));
  int code = http.POST((uint8_t *)body, length);
  int size = http.getSize();
  if (code == 200 && size > 0 && size < (int)sizeof(inbox)) {
    String reply = http.getString();
    if (sameSignature(http.header("X-FYP-Signature"), signature("rsp", boot, counter, reply.c_str()))) {
      portENTER_CRITICAL(&lock);
      // drop exactly the acks that were delivered (new ones may have arrived)
      int keep = 0;
      for (int i = 0; i < ackCount; i++) {
        bool delivered = false;
        for (int j = 0; j < sentCount; j++) delivered |= acks[i].id == sent[j].id;
        if (!delivered) acks[keep++] = acks[i];
      }
      ackCount = keep;
      if (!inboxFull) { strlcpy(inbox, reply.c_str(), sizeof(inbox)); inboxFull = true; }
      portEXIT_CRITICAL(&lock);
    }
  }
  http.end();
}

static void netTask(void *) {
  uint32_t counter = 0, retry = 0, retryGap = 5000;
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  // made after the radio is on (better randomness); the boot count keeps it from repeating
  char boot[9];
  snprintf(boot, sizeof(boot), "%04x%04x", (unsigned)(bootCount & 0xFFFF), (unsigned)(esp_random() & 0xFFFF));
  static WiFiClient plain;
  static WiFiClientSecure secure;
  static HTTPClient http;
  bool tls = strncmp(SERVER_URL, "https://", 8) == 0;
  if (tls) secure.setCACert(SERVER_CA);  // no setInsecure(): a wrong certificate means no connection
  WiFiClient &client = tls ? static_cast<WiFiClient &>(secure) : plain;
  for (;;) {
    if (WiFi.status() == WL_CONNECTED) {
      retryGap = 5000;
      syncOnce(http, client, boot, ++counter);
    } else if (millis() - retry >= retryGap) {
      retry = millis();
      retryGap = min(retryGap * 2, (uint32_t)300000);
      WiFi.disconnect();
      WiFi.begin(WIFI_SSID, WIFI_PASS);
    }
    vTaskDelay(pdMS_TO_TICKS(SYNC_MS));
  }
}

// ---------------------------------------------------------------- main
static void publish(bool sensorsRead) {
  static uint32_t seq = 0, readAt = 0;
  if (sensorsRead) { seq++; readAt = millis(); }
  Snapshot s;
  s.r = now_;
  s.sp = ctl.sp;
  s.fan = ctl.fan; s.hum = ctl.hum; s.cool = ctl.cool; s.pump = ctl.pump;
  s.manual = ctl.manual; s.blocked = ctl.pumpBlocked; s.fanWhy = ctl.fanWhy;
  s.manualLeft = ctl.manualLeftS(millis());
  s.takenMs = readAt;
  s.seq = seq;
  portENTER_CRITICAL(&lock);
  shared = s;
  portEXIT_CRITICAL(&lock);
}

static void printValue(const char *key, float v, int decimals) {
  if (isnan(v)) Serial.printf("%s=ERR,", key);
  else Serial.printf("%s=%.*f,", key, decimals, v);
}
static void printInt(const char *key, int v) {
  if (v < 0) Serial.printf("%s=ERR,", key);
  else Serial.printf("%s=%d,", key, v);
}

static void summary() {  // same ALL/CTRL lines as automatic_control_code.ino, for 10-data-logging
  Serial.print("ALL,");
  printValue("t1", now_.t1, 2); printValue("t2", now_.t2, 2); printValue("tavg", now_.tavg, 2);
  printValue("airT", now_.airT, 1); printValue("rh", now_.rh, 1);
  printInt("soil1", now_.soil1); printInt("soil2", now_.soil2); printInt("soil", now_.soil); printInt("co2", now_.co2);
  Serial.printf("co2warm=%d\n", now_.warm ? 1 : 0);
  Serial.printf("CTRL,mode=%s,fan=%d,hum=%d,cool=%d,pump=%d,fanWhy=%s\n",
                ctl.manual ? "MANUAL" : "AUTO", ctl.fan, ctl.hum, ctl.cool, ctl.pump, ctl.fanWhy);
  if (ctl.pumpBlocked) Serial.println("WARN,pump_blocked=soil_not_rising");
}

void setup() {
  const uint8_t relays[4] = {PIN_HUM, PIN_FAN, PIN_PUMP, PIN_COOL};
  for (int i = 0; i < 4; i++) { digitalWrite(relays[i], LOW); pinMode(relays[i], OUTPUT); }  // OFF first
  Serial.begin(115200);
  pinMode(PIN_SOIL_PWR, OUTPUT);
  digitalWrite(PIN_SOIL_PWR, LOW);
  analogReadResolution(12);
  ds.begin();
  ds.setWaitForConversion(false);
  ds.requestTemperatures();
  dht.begin();
  co2Serial.begin(9600, SERIAL_8N1, PIN_CO2_RX, PIN_CO2_TX);
  co2Serial.setTimeout(100);
  const uint8_t abcOff[9] = {0xFF, 0x01, 0x79, 0, 0, 0, 0, 0, 0x86};
  co2Serial.write(abcOff, 9);

  esp_timer_create_args_t offArgs = {};
  offArgs.callback = forcePumpOff;
  offArgs.name = "pump-off";
  esp_timer_create(&offArgs, &pumpOff);
  enableLoopWDT();  // restart (relays OFF) if loop() stops for more than a few seconds
  ctl.begin(millis());
  prefs.begin("fyp-iot", false);
  bootCount = prefs.getUInt("boots", 0) + 1;
  prefs.putUInt("boots", bootCount);
  fyp::Setpoints saved;
  if (prefs.getBytesLength("sp") == sizeof(saved)) {
    prefs.getBytes("sp", &saved, sizeof(saved));
    if (fyp::setpointsValid(saved)) ctl.sp = saved;
  }
  publish(false);
  xTaskCreatePinnedToCore(netTask, "net", 12288, nullptr, 1, nullptr, 0);
}

void loop() {
  static uint32_t lastSensor = 0, lastSoil = 0;
  static bool first = true;
  uint32_t t = millis();
  if (now_.warm && t >= CO2_WARMUP_MS) now_.warm = false;  // latched: no restart when millis() wraps
  if (first ? t >= 2000 : t - lastSensor >= SENSOR_MS) {
    lastSensor = t;
    readDs();
    readDht();
    readCo2();
    if (first || t - lastSoil >= SOIL_MS) { lastSoil = t; readSoil(); }
    first = false;
    ctl.tick(millis(), inputs());
    writeRelays();
    publish(true);
    summary();
  }
  if (inboxFull) {
    static char reply[sizeof(inbox)];
    portENTER_CRITICAL(&lock);
    memcpy(reply, inbox, sizeof(inbox));
    inboxFull = false;
    portEXIT_CRITICAL(&lock);
    handleReply(reply);
    ctl.tick(millis(), inputs());
    writeRelays();
    publish(false);
  }
  serialCommands();
  if (!first) ctl.tick(millis(), inputs());
  writeRelays();
  delay(10);
}
