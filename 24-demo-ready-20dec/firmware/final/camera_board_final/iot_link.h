// iot_link.h  -  readings from the sensor board, forwarded to the Chamber app server (final).
// One-way: the sensor board sends a line every 5 s on GPIO4, this board receives it on GPIO32.
// Nothing received from the server is acted on: the reply is read and thrown away, the body always
// says "remote":false (the server then refuses commands and sends no set points).
// Wi-Fi runs on core 0, so photos are not delayed. Upload code merged from the Mushroom Chamber app client
// (20-iot/sketch/fyp_iot_client): signing, TLS, connection reuse, reconnect backoff, REBOOTED.
// Needs secrets.h (see secrets.h.example). Without it the upload is left out and the camera
// board works as before.
#pragma once

#if __has_include("secrets.h")
#include <WiFi.h>
#include <HTTPClient.h>
#include <WiFiClientSecure.h>
#include <mbedtls/md.h>
#include <esp_random.h>
#include "secrets.h"
#define IOT_ENABLED 1
#else
#define IOT_ENABLED 0
#endif

#ifndef SYNC_MS
#define SYNC_MS 5000            // upload period; can be set in secrets.h
#endif

const int LINK_RX = 32;
const uint32_t LINK_BAUD = 9600;

struct LinkData {
  bool have = false;
  unsigned long atMs = 0;
  uint32_t seq = 0, up = 0, flags = 0;
  char v[9][10];          // t1 t2 tavg airT rh soil1 soil2 soil co2 ; empty = no reading
  bool warm = true;
  char why[8] = "-";
  char rst[10] = "";      // sensor-board reset reason; empty when the line has no rst field (v1)
};
LinkData linkData;
portMUX_TYPE linkLock = portMUX_INITIALIZER_UNLOCKED;
uint32_t linkGood = 0, linkBad = 0;
volatile int iotLastHttp = 0;
volatile bool iotPause = false;   // true during a photo set: the upload task skips its cycle
static bool iotWaitLine = false;  // after a photo set: uploads stay paused until a fresh line
static uint32_t iotWaitGood = 0;
static unsigned long iotWaitMs = 0;
const unsigned long IOT_RESUME_MS = 7000;   // the sensor board sends every 5 s

enum { F_MANUAL = 1, F_FAN = 2, F_HUM = 4, F_COOL = 8, F_HEAT = 16, F_PUMP = 32, F_BLOCKED = 64, F_WATER_OK = 128 };

// "$FYP,seq,up,t1,t2,tavg,airT,rh,soil1,soil2,soil,co2,warm,flags,why,rst*XX"  (15 fields)
// The 14-field v1 line (no rst) is accepted too, so the two boards can be flashed one at a time.
bool linkParse(const char* line) {
  if (strncmp(line, "$FYP,", 5) != 0) return false;
  const char* star = strrchr(line, '*');
  if (!star || strlen(star) != 3) return false;
  uint8_t sum = 0;
  for (const char* p = line + 1; p < star; p++) sum ^= (uint8_t)*p;
  if (strtoul(star + 1, nullptr, 16) != sum) return false;

  char body[160];
  size_t n = star - (line + 5);
  if (n >= sizeof(body)) return false;
  memcpy(body, line + 5, n);
  body[n] = 0;

  char* field[15];
  int count = 0;
  char* p = body;
  for (;;) {
    if (count == 15) return false;           // more than 15 fields
    field[count++] = p;
    char* c = strchr(p, ',');
    if (!c) break;
    *c = 0;
    p = c + 1;
  }
  if (count != 14 && count != 15) return false;

  LinkData d;
  d.have = true;
  d.atMs = millis();
  d.seq = strtoul(field[0], nullptr, 10);
  d.up = strtoul(field[1], nullptr, 10);
  for (int i = 0; i < 9; i++) strlcpy(d.v[i], field[2 + i], sizeof(d.v[i]));
  d.warm = field[11][0] == '1';
  d.flags = strtoul(field[12], nullptr, 10);
  strlcpy(d.why, field[13], sizeof(d.why));
  if (count == 15) {
    // Only A-Z and '_' (the resetName() table), so the value can go into the JSON as is.
    bool ok = strlen(field[14]) < sizeof(d.rst);
    for (const char* q = field[14]; ok && *q; q++) ok = (*q >= 'A' && *q <= 'Z') || *q == '_';
    if (ok) strlcpy(d.rst, field[14], sizeof(d.rst));
  }
  portENTER_CRITICAL(&linkLock);
  linkData = d;
  portEXIT_CRITICAL(&linkLock);
  return true;
}

// Receiver line buffer. Characters are stored only after a '$', so the half line left in the
// UART by a Camera 2 photo (or by the switch back) is dropped instead of counted as a bad line.
static char linkLine[160];
static size_t linkLen = 0;
static bool linkSynced = false;

void linkResync() {
  linkLen = 0;
  linkSynced = false;
}

// Called at the start and at the end of a photo set. No link line is parsed while the photos are
// taken, so the last reading is old by the end. Uploads start again at the first fresh line, or
// after IOT_RESUME_MS if none comes (a link that really is dead then reports STALE).
void iotHold() {
  iotWaitLine = false;
  iotPause = true;
}

void iotRelease() {
  iotWaitGood = linkGood;
  iotWaitMs = millis();
  iotWaitLine = true;
}

void linkPoll(HardwareSerial& port) {
  while (port.available()) {
    char c = port.read();
    if (c == '$') { linkLen = 0; linkSynced = true; }
    if (!linkSynced) continue;
    if (c == '\n') {
      linkLine[linkLen] = 0;
      if (linkLen) { if (linkParse(linkLine)) linkGood++; else linkBad++; }
      linkResync();
    } else if (c != '\r' && linkLen < sizeof(linkLine) - 1) {
      linkLine[linkLen++] = c;
    }
  }
  if (iotWaitLine && (linkGood != iotWaitGood || millis() - iotWaitMs >= IOT_RESUME_MS)) {
    iotWaitLine = false;
    iotPause = false;
  }
}

#if IOT_ENABLED
#ifndef DEVICE_ID
#define DEVICE_ID "board1"
#endif
#ifndef SERVER_CA
#define SERVER_CA ""
#endif

// Same targets as heat_cool_control_code.ino; shown in the app, never sent back to the chamber.
#define IOT_SETPOINTS "{\"co2_fan_on\":1000,\"co2_fan_off\":800,\"rh_fan_on\":95,\"rh_fan_off\":90," \
  "\"rh_hum_on\":85,\"rh_hum_off\":90,\"t_cool_on\":25,\"t_cool_off\":22,\"soil_pump_on\":60}"

static const char* tf(bool b) { return b ? "true" : "false"; }

// Format checked by 20-iot/tools/test_camera_link.py: keep it one snprintf with these arguments.
static const char IOT_BODY[] =
  "{\"proto\":\"fyp-iot/1\",\"status\":{\"schema\":\"fyp-sensor-status/1\",\"source\":\"board\","
  "\"device\":{\"uptime_s\":%u,\"boot_count\":null,\"reset_reason\":%s,\"heap_free\":%u,\"fw\":\"fyp-final-1\"},"
  "\"net\":{\"mode\":\"STA\",\"rssi_dbm\":%d},"
  "\"sample\":{\"seq\":%u,\"age_s\":%.1f,\"stale\":%s,\"time\":null},"
  "\"sensors\":{\"t1\":%s,\"t2\":%s,\"tavg\":%s,\"airT\":%s,\"rh\":%s,\"soil1\":%s,\"soil2\":%s,\"soil\":%s,\"co2\":%s,\"co2warm\":%s},"
  "\"sensor_err\":[%s],"
  "\"control\":{\"mode\":\"%s\",\"fan\":%s,\"hum\":%s,\"cool\":%s,\"pump\":%s,\"pump_blocked\":%s,"
  "\"fanWhy\":\"%s\",\"temp_ctrl\":%s,\"temp_src\":%s,\"heat\":%s,\"water_ok\":%s},"
  "\"alerts\":[%s]},\"setpoints\":" IOT_SETPOINTS ",\"manual_left_s\":0,\"remote\":false,\"acks\":[]}";

static size_t iotBody(char* out, size_t size, const LinkData& d) {
  static const char* NAMES[9] = {"t1", "t2", "tavg", "airT", "rh", "soil1", "soil2", "soil", "co2"};
  const char* v[9];
  char errors[96] = "";
  bool anyError = false;
  for (int i = 0; i < 9; i++) {
    v[i] = d.v[i][0] ? d.v[i] : "null";
    if (!d.v[i][0]) {
      size_t used = strlen(errors);
      snprintf(errors + used, sizeof(errors) - used, "%s\"%s\"", anyError ? "," : "", NAMES[i]);
      anyError = true;
    }
  }
  float age = (millis() - d.atMs) / 1000.0f;
  bool stale = age > 15;
  // The sensor board controls on the probe average (TEMP_USE_DS_AVERAGE), so report that first.
  const char* temp = d.v[2][0] ? d.v[2] : v[3];                       // tavg, else air temperature
  const char* src = d.v[2][0] ? "\"tavg\"" : (d.v[3][0] ? "\"airT\"" : "null");
  // T_HIGH / T_LOW say "Air temperature" in the app: air first, probe average as backup.
  const char* airFirst = d.v[3][0] ? d.v[3] : (d.v[2][0] ? d.v[2] : nullptr);
  float t = airFirst ? atof(airFirst) : NAN;
  float rh = d.v[4][0] ? atof(d.v[4]) : NAN;
  const char* why = (!strcmp(d.why, "CO2") || !strcmp(d.why, "RH") || !strcmp(d.why, "CO2+RH")) ? d.why : "-";
  char reset[14] = "null";
  if (d.rst[0]) snprintf(reset, sizeof(reset), "\"%s\"", d.rst);
  bool mildReset = !strcmp(d.rst, "POWERON") || !strcmp(d.rst, "SW") || !strcmp(d.rst, "EXT");

  // Only codes in validate.py ALERT_CODES, at most 12 (this list has exactly 12).
  const struct { bool on; const char* code; const char* level; } alerts[] = {
    {stale, "STALE", "alarm"},
    {d.up < 600 && d.rst[0] != 0, "REBOOTED", mildReset ? "warn" : "alarm"},
    {!(d.flags & F_WATER_OK), "WATER_LOW", "alarm"},
    {(d.flags & F_BLOCKED) != 0, "PUMP_BLOCKED", "alarm"},
    {(d.flags & F_MANUAL) != 0, "MANUAL_MODE", "alarm"},
    {anyError, "SENSOR_ERR", "warn"},
    {d.warm, "CO2_WARMUP", "info"},
    {!d.warm && d.v[8][0] && atoi(d.v[8]) > 1000, "CO2_HIGH", "warn"},
    {!isnan(t) && t > 25, "T_HIGH", "warn"},
    {!isnan(t) && t < 18, "T_LOW", "warn"},
    {!isnan(rh) && rh > 90, "RH_HIGH", "info"},
    {!isnan(rh) && rh < 85, "RH_LOW", "info"}};
  char list[560] = "";
  int count = 0;
  for (const auto& a : alerts) {
    if (!a.on || count >= 12) continue;
    size_t used = strlen(list);
    snprintf(list + used, sizeof(list) - used, "%s{\"code\":\"%s\",\"level\":\"%s\"}", count++ ? "," : "", a.code, a.level);
  }

  int n = snprintf(out, size, IOT_BODY,
    (unsigned)d.up, reset, (unsigned)ESP.getFreeHeap(), (int)min(0, (int)WiFi.RSSI()),
    (unsigned)d.seq, age, tf(stale),
    v[0], v[1], v[2], v[3], v[4], v[5], v[6], v[7], v[8], tf(d.warm),
    errors,
    (d.flags & F_MANUAL) ? "MANUAL" : "AUTO", tf(d.flags & F_FAN), tf(d.flags & F_HUM), tf(d.flags & F_COOL),
    tf(d.flags & F_PUMP), tf(d.flags & F_BLOCKED), why, temp, src, tf(d.flags & F_HEAT), tf(d.flags & F_WATER_OK),
    list);
  return (n > 0 && (size_t)n < size) ? (size_t)n : 0;
}

static String iotSign(const char* boot, uint32_t counter, const char* body) {
  static char msg[2300];
  int n = snprintf(msg, sizeof(msg), "req\n%s\n%u\n%s", boot, (unsigned)counter, body);
  if (n < 0 || (size_t)n >= sizeof(msg)) return String();
  uint8_t mac[32];
  if (mbedtls_md_hmac(mbedtls_md_info_from_type(MBEDTLS_MD_SHA256), (const uint8_t*)DEVICE_KEY,
                      strlen(DEVICE_KEY), (const uint8_t*)msg, n, mac) != 0) return String();
  char hex[65];
  for (int i = 0; i < 32; i++) snprintf(hex + 2 * i, 3, "%02x", mac[i]);
  return String(hex);
}

// One upload. The reply is read only to empty the connection for reuse; it is never parsed.
static void iotSyncOnce(HTTPClient& http, WiFiClient& client, const char* boot, uint32_t& counter) {
  static char body[2200];
  LinkData d;
  portENTER_CRITICAL(&linkLock);
  d = linkData;
  portEXIT_CRITICAL(&linkLock);
  if (!d.have) return;                       // nothing from the sensor board yet
  size_t length = iotBody(body, sizeof(body), d);
  if (!length) return;
  http.setReuse(true);                       // one TLS connection instead of a handshake per upload
  http.setConnectTimeout(5000);
  http.setTimeout(5000);
  if (!http.begin(client, String(SERVER_URL) + "/api/v1/device/sync")) return;
  ++counter;
  http.addHeader("Content-Type", "application/json");
  http.addHeader("X-FYP-Device", DEVICE_ID);
  http.addHeader("X-FYP-Boot", boot);
  http.addHeader("X-FYP-Counter", String(counter));
  http.addHeader("X-FYP-Signature", iotSign(boot, counter, body));
  int code = http.POST((uint8_t*)body, length);
  iotLastHttp = code;
  int size = http.getSize();
  if (code > 0 && size > 0 && size < 1024) http.getString();   // discarded
  http.end();
}

// Never prints: the USB port carries the photos.
static void iotTask(void*) {
  static WiFiClient plain;
  static WiFiClientSecure secure;
  static HTTPClient http;
  bool tls = strncmp(SERVER_URL, "https://", 8) == 0;
  if (tls) secure.setCACert(SERVER_CA);        // no setInsecure(): a wrong certificate means no connection
  WiFiClient& client = tls ? static_cast<WiFiClient&>(secure) : plain;
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  char boot[9];                                // made after the radio is on (better randomness)
  snprintf(boot, sizeof(boot), "%08x", (unsigned)esp_random());
  uint32_t counter = 0, retry = millis(), retryGap = 5000;
  for (;;) {
    if (WiFi.status() == WL_CONNECTED) {
      retryGap = 5000;
      if (!iotPause) iotSyncOnce(http, client, boot, counter);
    } else if (millis() - retry >= retryGap) { // 5 s, doubling to 300 s while Wi-Fi stays down
      retry = millis();
      retryGap = min(retryGap * 2, (uint32_t)300000);
      WiFi.disconnect();
      WiFi.begin(WIFI_SSID, WIFI_PASS);
    }
    vTaskDelay(pdMS_TO_TICKS(SYNC_MS));
  }
}
#endif

void iotBegin() {
#if IOT_ENABLED
  xTaskCreatePinnedToCore(iotTask, "iot", 12288, nullptr, 1, nullptr, 0);
#endif
}

void iotStatus() {
  LinkData d;
  portENTER_CRITICAL(&linkLock);
  d = linkData;
  portEXIT_CRITICAL(&linkLock);
  Serial.printf("NET link_lines=%u bad=%u", (unsigned)linkGood, (unsigned)linkBad);
  if (d.have) Serial.printf(" last_line_s=%lu rst=%s", (millis() - d.atMs) / 1000, d.rst[0] ? d.rst : "-");
#if IOT_ENABLED
  Serial.printf(" wifi=%s last_http=%d\n", WiFi.status() == WL_CONNECTED ? "OK" : "DOWN", iotLastHttp);
#else
  Serial.println(" wifi=OFF (no secrets.h)");
#endif
}
