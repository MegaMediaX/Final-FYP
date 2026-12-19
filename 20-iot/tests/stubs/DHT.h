#pragma once
#include "Arduino.h"
#define DHT22 22
struct DHT { DHT(int, int); void begin(); float readHumidity(); float readTemperature(); };
