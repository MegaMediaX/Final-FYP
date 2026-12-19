#pragma once
#include "Arduino.h"
#include "Wire.h"
#include "esp_camera.h"
namespace sim {
extern int dsCount; extern float dsTemp[4]; extern int dsRequests;
extern float dhtT, dhtH; extern int dhtReads;
extern bool i2cPresent;
void addCoroutine(const std::string &name, std::function<void()> fn);
void addBoard(const std::string &name, void (*setupFn)(), void (*loopFn)(), uint64_t loopCostUs);
void run(uint64_t untilUs);
}
