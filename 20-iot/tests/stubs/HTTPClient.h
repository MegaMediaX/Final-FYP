#pragma once
#include "Arduino.h"
#include "WiFi.h"
struct HTTPClient { void setConnectTimeout(int); void setTimeout(int); bool begin(WiFiClient &, const String &); void setReuse(bool); void collectHeaders(const char **, size_t); void addHeader(const char *, const String &); int POST(uint8_t *, size_t); int getSize(); String getString(); String header(const char *); void end(); };
