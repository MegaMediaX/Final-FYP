#pragma once
#include "Arduino.h"
#define DHT11 11
#define DHT22 22
namespace sim { extern float dhtT, dhtH; extern int dhtReads; }
class DHT {
 public:
  DHT(uint8_t p, uint8_t t, uint8_t = 6) : pin(p), type(t) {}
  uint8_t pin, type;
  void begin(uint8_t = 55) {}
  float readHumidity(bool = false) { sim::dhtReads++; return sim::dhtH; }
  float readTemperature(bool = false, bool = false) { return sim::dhtT; }
};
