#pragma once
#include "Arduino.h"
namespace sim { extern bool i2cPresent; }
class TwoWire {
 public:
  bool begin(int = -1, int = -1, uint32_t = 0) { return true; }
  void setClock(uint32_t) {}
  void beginTransmission(uint8_t) {}
  size_t write(uint8_t) { return 1; }
  uint8_t endTransmission(bool = true) { return sim::i2cPresent ? 0 : 2; }
  uint8_t requestFrom(uint8_t, uint8_t n, bool = true) { left = sim::i2cPresent ? n : 0; return left; }
  int available() { return left; }
  int read() { if (!left) return -1; left--; return 0x12; }  // BCD-ish fake RTC byte
  int left = 0;
};
extern TwoWire Wire;
