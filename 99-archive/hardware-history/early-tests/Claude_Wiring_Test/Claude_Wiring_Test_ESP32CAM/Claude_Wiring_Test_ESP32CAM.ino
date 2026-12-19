// Claude_Wiring_Test_ESP32CAM.ino
// Test firmware for an AI-Thinker ESP32-CAM (Camera 1 or Camera 2).
//
// Set CAM_ID below to "CAM1" or "CAM2" BEFORE flashing each board.
//
// What it checks, printed on Serial (UART0 = GPIO1/GPIO3, the link to the camera ESP32):
//   1. PSRAM present
//   2. Camera init with the AI-Thinker pin map
//   3. One JPEG capture, checked for a non-empty frame that starts with FF D8
//   4. Replies to "PING" with "PONG <CAM_ID>" (used by the controller's link test)
//
// Flashing: Board "AI Thinker ESP32-CAM" (esp32:esp32:esp32cam). Connect the
// ESP32-CAM's IO0 to GND and press RESET to enter programming mode. Remove the
// IO0 jumper afterwards and press RESET again to run.
//
// Note: UART0 is also the programming port, so the controller link and USB
// programming share these pins. Power the camera from the 5 V supply, not USB,
// once the link is wired.

#include "esp_camera.h"

#define CAM_ID "CAM2"    // <-- change to "CAM2" for the second camera

// AI-Thinker ESP32-CAM pin map
#define PWDN_GPIO_NUM     32
#define RESET_GPIO_NUM    -1
#define XCLK_GPIO_NUM      0
#define SIOD_GPIO_NUM     26
#define SIOC_GPIO_NUM     27
#define Y9_GPIO_NUM       35
#define Y8_GPIO_NUM       34
#define Y7_GPIO_NUM       39
#define Y6_GPIO_NUM       36
#define Y5_GPIO_NUM       21
#define Y4_GPIO_NUM       19
#define Y3_GPIO_NUM       18
#define Y2_GPIO_NUM        5
#define VSYNC_GPIO_NUM    25
#define HREF_GPIO_NUM     23
#define PCLK_GPIO_NUM     22

int passCount = 0;
int failCount = 0;

// Replies go out on UART0 to the controller, so keep each line on its own.
void report(const char* name, bool ok, const String& detail) {
  if (ok) passCount++; else failCount++;
  Serial.printf("%s %s %s - %s\n", ok ? "PASS" : "FAIL", CAM_ID, name, detail.c_str());
}

bool cameraInit() {
  camera_config_t config;
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer = LEDC_TIMER_0;
  config.pin_d0 = Y2_GPIO_NUM;
  config.pin_d1 = Y3_GPIO_NUM;
  config.pin_d2 = Y4_GPIO_NUM;
  config.pin_d3 = Y5_GPIO_NUM;
  config.pin_d4 = Y6_GPIO_NUM;
  config.pin_d5 = Y7_GPIO_NUM;
  config.pin_d6 = Y8_GPIO_NUM;
  config.pin_d7 = Y9_GPIO_NUM;
  config.pin_xclk = XCLK_GPIO_NUM;
  config.pin_pclk = PCLK_GPIO_NUM;
  config.pin_vsync = VSYNC_GPIO_NUM;
  config.pin_href = HREF_GPIO_NUM;
  config.pin_sccb_sda = SIOD_GPIO_NUM;
  config.pin_sccb_scl = SIOC_GPIO_NUM;
  config.pin_pwdn = PWDN_GPIO_NUM;
  config.pin_reset = RESET_GPIO_NUM;
  config.xclk_freq_hz = 20000000;
  config.pixel_format = PIXFORMAT_JPEG;
  config.frame_size = psramFound() ? FRAMESIZE_VGA : FRAMESIZE_QVGA;
  config.jpeg_quality = 12;
  config.fb_count = 1;
  config.fb_location = CAMERA_FB_IN_PSRAM;

  esp_err_t err = esp_camera_init(&config);
  return err == ESP_OK;
}

void testCapture() {
  camera_fb_t* fb = esp_camera_fb_get();
  if (!fb) {
    report("camera capture", false, "esp_camera_fb_get returned null");
    return;
  }
  bool jpeg = (fb->len > 2 && fb->buf[0] == 0xFF && fb->buf[1] == 0xD8);
  bool ok = (fb->len > 1000 && jpeg);
  report("camera capture", ok,
         String(fb->len) + " bytes, " + String(fb->width) + "x" + String(fb->height) +
         (jpeg ? ", JPEG header OK" : ", JPEG header MISSING"));
  esp_camera_fb_return(fb);
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  Serial.printf("READY %s\n", CAM_ID);
  Serial.println("=== ESP32-CAM wiring test (Claude_Wiring_Test_ESP32CAM) ===");

  if (psramFound()) {
    report("PSRAM", true, "found");
  } else {
    report("PSRAM", false, "not found; capture uses QVGA");
  }

  bool camOk = cameraInit();
  report("camera init", camOk, camOk ? "OK" : "esp_camera_init failed (check the ribbon cable and 5 V supply)");
  if (camOk) testCapture();

  Serial.printf("=== SUMMARY %s: %d passed, %d failed ===\n", CAM_ID, passCount, failCount);
  Serial.println("Waiting for PING on the UART link.");
}

void loop() {
  // Answer PING from the controller. Done on the same serial port as the reports.
  if (Serial.available()) {
    String line = Serial.readStringUntil('\n');
    line.trim();
    if (line == "PING") {
      Serial.printf("PONG %s\n", CAM_ID);
    }
  }
  delay(5);
}
