// Stand-ins for a HOST SYNTAX CHECK of the sketch only. Signatures are approximations of
// esp32 core 2.0.17; passing this check does NOT mean the sketch builds for the ESP32.
#pragma once
#include <cctype>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
using std::isnan;
#define HIGH 1
#define LOW 0
#define OUTPUT 1
#define SERIAL_8N1 0
template <class T, class U> auto min(T a, U b) -> decltype(a + b) { return a < b ? a : b; }
template <class T, class L, class H> T constrain(T x, L lo, H hi) { return x < lo ? lo : x > hi ? hi : x; }
void digitalWrite(int, int); void pinMode(int, int); void delay(uint32_t); uint32_t millis();
int analogRead(int); void analogReadResolution(int); uint32_t esp_random();
size_t strlcpy(char *, const char *, size_t);
struct String : std::string {
  String() {} String(const char *s) : std::string(s) {} String(unsigned v) : std::string(std::to_string(v)) {}
  String operator+(const char *s) const { String r(*this); r.append(s); return r; }
};
struct HardwareSerial {
  HardwareSerial(int = 0) {} void begin(long, int = 0, int = -1, int = -1); void setTimeout(int);
  int available(); int read(); size_t write(const uint8_t *, size_t); size_t readBytes(uint8_t *, size_t);
  void print(const char *); void println(const char *);
  void printf(const char *, ...) __attribute__((format(printf, 2, 3)));
};
extern HardwareSerial Serial;
struct EspClass { uint32_t getFreeHeap(); }; extern EspClass ESP;
enum esp_reset_reason_t { ESP_RST_POWERON, ESP_RST_EXT, ESP_RST_SW, ESP_RST_PANIC, ESP_RST_INT_WDT,
                          ESP_RST_TASK_WDT, ESP_RST_WDT, ESP_RST_BROWNOUT };
esp_reset_reason_t esp_reset_reason();
struct portMUX_TYPE {}; 
#define portMUX_INITIALIZER_UNLOCKED {}
#define portENTER_CRITICAL(m) (void)(m)
#define portEXIT_CRITICAL(m) (void)(m)
#define pdMS_TO_TICKS(x) (x)
void vTaskDelay(int);
void xTaskCreatePinnedToCore(void (*)(void *), const char *, int, void *, int, void *, int);
void enableLoopWDT();
