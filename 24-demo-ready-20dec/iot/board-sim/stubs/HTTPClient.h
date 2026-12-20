// Records the request instead of sending it; simulate.py posts exactly these bytes.
#pragma once
#include "WiFi.h"
struct HTTPClient {
  std::string url, headers, body;
  void setReuse(bool) {} void setConnectTimeout(int) {} void setTimeout(int) {}
  bool begin(WiFiClient&, const String& u) { url = u; headers.clear(); return true; }
  void addHeader(const char* k, const String& v) { headers += std::string(k) + ": " + v + "\n"; }
  int POST(uint8_t* b, size_t n) { body.assign((char*)b, n); return 200; }
  int getSize() { return 0; } String getString() { return String(); } void end() {}
};
