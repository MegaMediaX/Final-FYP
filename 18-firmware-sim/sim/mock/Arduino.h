// Host-side mock of the Arduino-ESP32 API, written for 18-firmware-sim.
// Virtual time in microseconds; every time advance moves bytes on the virtual UART wires.
// Pins, serial traffic and sensor values are logged / scripted by the scenario driver.
#pragma once
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cctype>
#include <cmath>
#include <cstdarg>
#include <string>
#include <deque>
#include <vector>
#include <functional>
#include <algorithm>

using std::isnan;
typedef uint8_t byte;
typedef bool boolean;
#define HIGH 1
#define LOW 0
#define INPUT 0x01
#define OUTPUT 0x03
#define INPUT_PULLUP 0x05
#define SERIAL_8N1 0x800001c
#define ADC_11db 3
#define ADC_0db 0
#define DEC 10
#define HEX 16
#ifndef constrain
#define constrain(amt, low, high) ((amt) < (low) ? (low) : ((amt) > (high) ? (high) : (amt)))
#endif

namespace sim {
// ---------------------------------------------------------------- clock
extern uint64_t nowUs;          // true elapsed time
extern uint32_t millisOffset;   // added to millis() (rollover tests)
void advanceUs(uint64_t us);    // defined in sim_core.cpp: pumps wires, runs hooks
// ---------------------------------------------------------------- pins
struct PinEvent { uint64_t us; int pin; int mode; int level; };
extern std::vector<PinEvent> pinLog;
extern int pinMode_[40];
extern int pinLevel[40];
extern std::function<int(int)> analogSource;    // pin -> raw 0..4095
extern std::function<int(int)> digitalSource;   // pin -> level (inputs)
}

inline unsigned long millis() { return (uint32_t)(sim::nowUs / 1000ULL) + sim::millisOffset; }
inline unsigned long micros() { return (uint32_t)(sim::nowUs + (uint64_t)sim::millisOffset * 1000ULL); }
inline void delay(uint32_t ms) { sim::advanceUs((uint64_t)ms * 1000ULL); }
inline void delayMicroseconds(uint32_t us) { sim::advanceUs(us); }
inline void yield() { sim::advanceUs(1); }
void pinMode(uint8_t pin, uint8_t mode);
void digitalWrite(uint8_t pin, uint8_t val);
int digitalRead(uint8_t pin);
int analogRead(uint8_t pin);
inline void analogReadResolution(uint8_t) {}
inline void analogSetPinAttenuation(uint8_t, int) {}
inline unsigned long pulseIn(uint8_t, uint8_t, unsigned long = 1000000UL) { return 0; }
inline long map(long x, long a, long b, long c, long d) { return (x - a) * (d - c) / (b - a) + c; }

// ---------------------------------------------------------------- String (subset)
class String {
 public:
  std::string s;
  String() {}
  String(const char *c) : s(c ? c : "") {}
  String(const std::string &x) : s(x) {}
  String(char c) : s(1, c) {}
  String(int v) : s(std::to_string(v)) {}
  String(unsigned v) : s(std::to_string(v)) {}
  String(long v) : s(std::to_string(v)) {}
  String(unsigned long v) : s(std::to_string(v)) {}
  String(float v, int d = 2) { char b[32]; snprintf(b, 32, "%.*f", d, v); s = b; }
  unsigned length() const { return s.size(); }
  String &operator+=(char c) { s += c; return *this; }
  String &operator+=(const char *c) { s += c; return *this; }
  String &operator+=(const String &o) { s += o.s; return *this; }
  friend String operator+(const String &a, const String &b) { return String(a.s + b.s); }
  friend String operator+(const String &a, const char *b) { return String(a.s + b); }
  friend String operator+(const char *a, const String &b) { return String(std::string(a) + b.s); }
  bool operator==(const char *o) const { return s == o; }
  bool operator==(const String &o) const { return s == o.s; }
  bool operator!=(const char *o) const { return s != o; }
  char operator[](unsigned i) const { return i < s.size() ? s[i] : 0; }
  void trim() {
    size_t a = s.find_first_not_of(" \t\r\n"); size_t b = s.find_last_not_of(" \t\r\n");
    s = (a == std::string::npos) ? "" : s.substr(a, b - a + 1);
  }
  bool startsWith(const char *p) const { return s.rfind(p, 0) == 0; }
  bool startsWith(const String &p) const { return s.rfind(p.s, 0) == 0; }
  String substring(unsigned a) const { return a >= s.size() ? String() : String(s.substr(a)); }
  String substring(unsigned a, unsigned b) const { return a >= s.size() ? String() : String(s.substr(a, b - a)); }
  long toInt() const { return atol(s.c_str()); }
  float toFloat() const { return atof(s.c_str()); }
  const char *c_str() const { return s.c_str(); }
  int indexOf(char c) const { auto p = s.find(c); return p == std::string::npos ? -1 : (int)p; }
  void toUpperCase() { for (auto &c : s) c = toupper(c); }
};

// ---------------------------------------------------------------- HardwareSerial
// A UART end. TX bytes go on a wire with baud-rate timing to the peer's RX buffer
// (bounded; overflow bytes are dropped and counted). Port 0 with no peer = "USB to laptop".
class HardwareSerial;
namespace sim { void registerUart(HardwareSerial *u); }
class HardwareSerial {
 public:
  struct Timed { uint64_t at; uint8_t b; };
  explicit HardwareSerial(int n) : num(n) { sim::registerUart(this); }
  int num;
  uint32_t baud = 0;
  int rxPin = -1, txPin = -1;
  bool begun = false;
  size_t rxCap = 256 + 128;               // ring buffer (core default 256) + 128-byte HW FIFO
  std::deque<uint8_t> rx;                 // received, readable
  std::deque<Timed> wire;                 // in flight towards the peer (or the laptop)
  uint64_t lineFreeAt = 0;
  HardwareSerial *peer = nullptr;         // where TX bytes arrive
  std::string laptop;                     // bytes that reached the laptop (port with no peer)
  uint64_t dropped = 0;
  unsigned long timeoutMs = 1000;
  std::string name = "UART";
  void begin(unsigned long b, uint32_t = SERIAL_8N1, int8_t rp = -1, int8_t tp = -1, bool = false, unsigned long = 20000UL, uint8_t = 112) {
    baud = b; rxPin = rp; txPin = tp; begun = true;
  }
  void end() { begun = false; }
  void setRxBufferSize(size_t n) { rxCap = n + 128; }
  void setTimeout(unsigned long t) { timeoutMs = t; }
  operator bool() const { return true; }
  void flush() { while (!wire.empty()) sim::advanceUs(100); }
  // --- line model
  uint64_t byteUs() const { return baud ? (10ULL * 1000000ULL) / baud : 1; }
  void deliver(uint64_t now) {
    while (!wire.empty() && wire.front().at <= now) {
      uint8_t b = wire.front().b; wire.pop_front();
      if (peer) { if (peer->rx.size() < peer->rxCap) peer->rx.push_back(b); else peer->dropped++; }
      else laptop.push_back((char)b);
    }
  }
  size_t write(uint8_t b) {
    if (!begun) return 0;   // writes before begin() are lost (matches the core)
    // TX FIFO is 128 bytes: block while more than 128 bytes wait on the line
    while (wire.size() >= 128) sim::advanceUs(byteUs());
    uint64_t start = std::max(sim::nowUs, lineFreeAt);
    lineFreeAt = start + byteUs();
    wire.push_back({lineFreeAt, b});
    return 1;
  }
  size_t write(const uint8_t *p, size_t n) { for (size_t i = 0; i < n; i++) write(p[i]); return n; }
  size_t write(const char *p, size_t n) { return write((const uint8_t *)p, n); }
  size_t print(const char *s) { return write((const uint8_t *)s, strlen(s)); }
  size_t print(const String &s) { return print(s.c_str()); }
  size_t print(char c) { return write((uint8_t)c); }
  size_t print(int v, int base = DEC) { char b[24]; snprintf(b, 24, base == HEX ? "%X" : "%d", v); return print(b); }
  size_t print(unsigned v, int base = DEC) { char b[24]; snprintf(b, 24, base == HEX ? "%X" : "%u", v); return print(b); }
  size_t print(long v, int base = DEC) { char b[24]; snprintf(b, 24, base == HEX ? "%lX" : "%ld", v); return print(b); }
  size_t print(unsigned long v, int base = DEC) { char b[24]; snprintf(b, 24, base == HEX ? "%lX" : "%lu", v); return print(b); }
  size_t print(double v, int d = 2) { char b[40]; snprintf(b, 40, "%.*f", d, v); return print(b); }
  size_t println() { return print("\r\n"); }
  template <typename T> size_t println(T v) { size_t n = print(v); return n + println(); }
  template <typename T> size_t println(T v, int x) { size_t n = print(v, x); return n + println(); }
  size_t printf(const char *fmt, ...) __attribute__((format(printf, 2, 3))) {
    char b[512]; va_list ap; va_start(ap, fmt); vsnprintf(b, sizeof b, fmt, ap); va_end(ap); return print(b);
  }
  int available() { sim::advanceUs(0); return (int)rx.size(); }
  int read() { if (rx.empty()) return -1; int b = rx.front(); rx.pop_front(); return b; }
  int peek() { return rx.empty() ? -1 : rx.front(); }
  size_t readBytes(uint8_t *buf, size_t n) {
    size_t got = 0; uint64_t t0 = sim::nowUs;
    while (got < n) {
      if (!rx.empty()) { buf[got++] = rx.front(); rx.pop_front(); t0 = sim::nowUs; continue; }
      if (sim::nowUs - t0 >= timeoutMs * 1000ULL) break;
      sim::advanceUs(50);
    }
    return got;
  }
  size_t readBytes(char *buf, size_t n) { return readBytes((uint8_t *)buf, n); }
  String readStringUntil(char term) {
    String out; uint64_t t0 = sim::nowUs;
    while (true) {
      if (!rx.empty()) { char c = rx.front(); rx.pop_front(); if (c == term) break; out += c; t0 = sim::nowUs; continue; }
      if (sim::nowUs - t0 >= timeoutMs * 1000ULL) break;
      sim::advanceUs(50);
    }
    return out;
  }
  // --- scenario side: inject bytes as if typed by the laptop / sent by a device
  void inject(const std::string &s) { for (char c : s) rx.push_back((uint8_t)c); }
};

namespace sim {
void registerUart(HardwareSerial *u);
}
extern HardwareSerial Serial;
extern HardwareSerial Serial1;
extern HardwareSerial Serial2;
