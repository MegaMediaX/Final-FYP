// camerascode_camera.ino  (version 2, 17 Dec 2026: colour lock added; protocol unchanged)
// Camera firmware for one AI-Thinker ESP32-CAM. Flash once per camera, with CAM_ID "CAM1" or "CAM2".
//
// Protocol on UART0 (GPIO1 TX / GPIO3 RX, linked to the camera ESP32):
//   controller sends "CAPTURE\n"   -> camera replies "CAPTURE_OK,<len>\n" followed by <len> raw JPEG bytes
//                                     or "CAPTURE_FAIL\n" if the capture did not work
//   controller sends "PING\n"      -> camera replies "PONG <CAM_ID>\n"
//                                     or "CAMERA_FAIL <CAM_ID>\n" if the camera is not working
// A camera that fails to start, or fails 3 captures in a row, restarts this board.
//
// Board: AI Thinker ESP32-CAM (esp32:esp32:esp32cam), esp32 core 2.0.17.
// Keep this sketch free of other Serial prints after boot, because they would corrupt the link.

#include "esp_camera.h"

#define CAM_ID "CAM2"    // <-- set to "CAM2" for the second camera

// Colour lock (17 Dec, from the 4 Dec design brief): auto white balance and auto exposure would
// "normalise away" the colour changes we want to detect, so after warm-up they are switched off
// and fixed values are used. Tune the three values below from the first real photos.
#define LOCK_COLOUR  1   // 1 = fixed white balance and exposure, 0 = automatic (old behaviour)
#define WB_PRESET    1   // 1 sunny (white LED light), 2 cloudy, 3 office, 4 home
#define AEC_VALUE  120   // exposure 0-1200 (was 300: clipped white paper under the LEDs, 18 Dec)
#define AGC_GAIN     2   // analogue gain 0-30: keep low to limit noise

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

const int INIT_TRIES = 3;
const int MAX_CAPTURE_FAILS = 3;
const unsigned long FAILED_RESTART_MS = 60000;   // camera dead: restart and try again

bool cameraOk = false;
int captureFails = 0;                             // captures failed in a row

bool cameraInit() {
  camera_config_t config = {};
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
  config.fb_location = psramFound() ? CAMERA_FB_IN_PSRAM : CAMERA_FB_IN_DRAM;
  config.grab_mode = CAMERA_GRAB_WHEN_EMPTY;
  for (int i = 0; i < INIT_TRIES; i++) {
    if (esp_camera_init(&config) == ESP_OK) return true;
    esp_camera_deinit();
    pinMode(PWDN_GPIO_NUM, OUTPUT);       // power-cycle the sensor before the next try
    digitalWrite(PWDN_GPIO_NUM, HIGH);
    delay(200);
    digitalWrite(PWDN_GPIO_NUM, LOW);
    delay(200);
  }
  return false;
}

// Grab and throw away frames, so the photo is fresh and auto white balance has settled.
// Without this the first frames come out with a strong green tint.
void discardFrames(int n) {
  for (int i = 0; i < n; i++) {
    camera_fb_t* old = esp_camera_fb_get();
    if (!old) break;                  // dead camera: do not wait for every frame to time out
    esp_camera_fb_return(old);
  }
}

void sendCapture() {
  discardFrames(2);
  camera_fb_t* fb = esp_camera_fb_get();
  if (!fb) {
    Serial.print("CAPTURE_FAIL\n");
    if (++captureFails >= MAX_CAPTURE_FAILS) {
      Serial.flush();
      ESP.restart();
    }
    return;
  }
  captureFails = 0;
  Serial.printf("CAPTURE_OK,%u\n", (unsigned)fb->len);
  Serial.write(fb->buf, fb->len);
  esp_camera_fb_return(fb);
}

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(2000);
  delay(1000);
  cameraOk = cameraInit();
  if (cameraOk) discardFrames(10);   // warm-up: let exposure and white balance settle
  if (cameraOk && LOCK_COLOUR) {
    sensor_t* s = esp_camera_sensor_get();
    s->set_wb_mode(s, WB_PRESET);      // a preset switches auto white balance off
    s->set_exposure_ctrl(s, 0);        // auto exposure off
    s->set_aec2(s, 0);
    s->set_aec_value(s, AEC_VALUE);
    s->set_gain_ctrl(s, 0);            // auto gain off
    s->set_agc_gain(s, AGC_GAIN);
    discardFrames(3);                  // let the fixed values take effect
  }
  // Only this one line is sent at boot, so the controller can tell the camera is alive.
  Serial.printf("READY %s %s\n", CAM_ID, cameraOk ? "CAMERA_OK" : "CAMERA_FAIL");
}

void loop() {
  if (!cameraOk && millis() >= FAILED_RESTART_MS) ESP.restart();
  if (!Serial.available()) {
    delay(5);
    return;
  }
  String cmd = Serial.readStringUntil('\n');
  cmd.trim();
  if (cmd == "CAPTURE") {
    if (cameraOk) sendCapture();
    else Serial.print("CAPTURE_FAIL\n");
  } else if (cmd == "PING") {
    // The controller counts only a line starting "PONG" as a working link.
    if (cameraOk && captureFails == 0) Serial.printf("PONG %s\n", CAM_ID);
    else Serial.printf("CAMERA_FAIL %s\n", CAM_ID);
  }
}
