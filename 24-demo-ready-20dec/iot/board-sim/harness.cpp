// sensor-board linkSend()  ->  text line  ->  camera-board linkPoll()/iotSyncOnce()  ->  signed request.
// link_send.inc is cut from sensor_board_final.ino and iot_link.h is used unchanged (see simulate.py).
#include "Arduino.h"
uint32_t fakeMs = 0; HardwareSerial Serial; EspClass ESP;
#include "WiFi.h"
WiFiClass WiFi;
#include "iot_link.h"

namespace sensor {
  enum esp_reset_reason_t { ESP_RST_POWERON, ESP_RST_EXT, ESP_RST_SW, ESP_RST_PANIC, ESP_RST_INT_WDT, ESP_RST_TASK_WDT, ESP_RST_WDT, ESP_RST_BROWNOUT };
  int resetWhy = ESP_RST_POWERON; uint64_t upUs = 0;
  esp_reset_reason_t esp_reset_reason() { return (esp_reset_reason_t)resetWhy; }
  uint64_t esp_timer_get_time() { return upUs; }
  int dsProbeCount; float probeTemperatureC[2], containerTemperatureC, airTemperatureC, airHumidityPct;
  bool dhtSensorOk, soilSensorOk, co2SensorOk, co2WarmingUp, waterOk, manualMode, fanOn, humOn, coolOn, heatOn, pumpOn, pumpBlocked;
  int soilProbePercent[2], soilMoisturePercent, co2Ppm; const char* fanReason = "-";
  const bool FLOAT_INTERLOCK = false;
  HardwareSerial Serial1;
  #include "link_send.inc"
}

// stdin: one scenario per line. stdout: the request the camera board would make.
int main() {
  using namespace sensor;
  static WiFiClient client; static HTTPClient http;
  uint32_t counter = 0; int t1ok, dht, soil, co2, warm, man, heat, cool, pump, blocked, fan, hum, age, up, rst, probes;
  while (scanf("%d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d", &probes, &dht, &soil, &co2, &warm, &man, &fan, &hum, &cool, &heat, &pump, &blocked, &up, &rst, &age, &t1ok) == 16) {
    dsProbeCount = probes; probeTemperatureC[0] = t1ok ? 22.31f : NAN; probeTemperatureC[1] = 22.44f;
    containerTemperatureC = probes ? 22.38f : NAN;
    dhtSensorOk = dht; airTemperatureC = 22.6f; airHumidityPct = 87.4f;
    soilSensorOk = soil; soilProbePercent[0] = soil ? 66 : -1; soilProbePercent[1] = soil ? 68 : -1; soilMoisturePercent = 67;
    co2SensorOk = co2; co2Ppm = 1200; co2WarmingUp = warm; manualMode = man; fanOn = fan; humOn = hum;
    coolOn = cool; heatOn = heat; pumpOn = pump; pumpBlocked = blocked; fanReason = fan ? "CO2+RH" : "-";
    upUs = (uint64_t)up * 1000000; resetWhy = rst;
    fakeMs += 6000; Serial1.tx.clear(); linkSend();   // note: the reset reason is fixed at the first call
    HardwareSerial link; link.rx = Serial1.tx;
    uint32_t bad = linkBad; linkPoll(link);
    if (linkBad != bad) { fprintf(stderr, "camera board rejected: %s", Serial1.tx.c_str()); return 2; }
    fakeMs += age * 1000;
    iotSyncOnce(http, client, "0badcafe", counter);
    printf("LINE %s", Serial1.tx.c_str());
    printf("URL %s\n%sBODY %s\n\n", http.url.c_str(), http.headers.c_str(), http.body.c_str());
  }
}
