// Minimal PC stand-ins so the real link code can run on a computer. Not the ESP32 library.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
using std::isnan;
using std::min;
extern uint32_t fakeMs;
inline uint32_t millis() { return fakeMs; }
inline size_t strlcpy(char* d, const char* s, size_t n) { if (n) { strncpy(d, s, n - 1); d[n - 1] = 0; } return strlen(s); }
struct String : std::string {
  String() {} String(const char* s) : std::string(s) {} String(const std::string& s) : std::string(s) {}
  String(unsigned v) : std::string(std::to_string(v)) {}
  String operator+(const char* s) const { return String(std::string(*this) + s); }
};
#define SERIAL_8N1 0
struct HardwareSerial {
  std::string tx, rx; size_t pos = 0;
  int available() { return (int)(rx.size() - pos); }
  int read() { return pos < rx.size() ? (unsigned char)rx[pos++] : -1; }
  void printf(const char* f, ...) { char b[512]; va_list a; va_start(a, f); vsnprintf(b, sizeof b, f, a); va_end(a); tx += b; }
  void println(const char* s) { tx += s; tx += "\n"; }
};
extern HardwareSerial Serial;
struct EspClass { uint32_t getFreeHeap() { return 150000; } }; extern EspClass ESP;
struct portMUX_TYPE {};
#define portMUX_INITIALIZER_UNLOCKED {}
#define portENTER_CRITICAL(m) (void)(m)
#define portEXIT_CRITICAL(m) (void)(m)
#define pdMS_TO_TICKS(x) (x)
inline void vTaskDelay(int) {}
inline void xTaskCreatePinnedToCore(void (*)(void*), const char*, int, void*, int, void*, int) {}
