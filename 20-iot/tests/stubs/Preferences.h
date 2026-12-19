#pragma once
#include "Arduino.h"
struct Preferences { bool begin(const char *, bool); size_t putBytes(const char *, const void *, size_t); size_t getBytes(const char *, void *, size_t); size_t getBytesLength(const char *); uint32_t getUInt(const char *, uint32_t); size_t putUInt(const char *, uint32_t); };
