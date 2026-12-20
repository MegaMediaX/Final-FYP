#pragma once
#include "Arduino.h"
#define WIFI_STA 1
#define WL_CONNECTED 3
struct WiFiClient {};
struct WiFiClass { void mode(int) {} void begin(const char*, const char*) {} int status() { return WL_CONNECTED; } void disconnect() {} int RSSI() { return -55; } };
extern WiFiClass WiFi;
