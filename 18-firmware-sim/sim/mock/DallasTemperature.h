#pragma once
#include "OneWire.h"
#define DEVICE_DISCONNECTED_C -127
typedef uint8_t DeviceAddress[8];
namespace sim { extern int dsCount; extern float dsTemp[4]; extern int dsRequests; }
class DallasTemperature {
 public:
  explicit DallasTemperature(OneWire *) {}
  void begin() {}
  void setResolution(uint8_t) {}
  void setWaitForConversion(bool) {}
  int getDeviceCount() { return sim::dsCount; }
  uint8_t getDS18Count() { return sim::dsCount; }
  bool getAddress(uint8_t *a, uint8_t i) { if (i >= sim::dsCount) return false; memset(a, 0, 8); a[0] = 0x28; a[7] = i; return true; }
  void requestTemperatures() { sim::dsRequests++; }
  float getTempC(const uint8_t *a) { int i = a[7]; return (i < sim::dsCount) ? sim::dsTemp[i] : DEVICE_DISCONNECTED_C; }
  float getTempCByIndex(uint8_t i) { return (i < sim::dsCount) ? sim::dsTemp[i] : DEVICE_DISCONNECTED_C; }
};
