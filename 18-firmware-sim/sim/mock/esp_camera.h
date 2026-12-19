#pragma once
#include "Arduino.h"
#define ESP_OK 0
#define ESP_FAIL -1
typedef int esp_err_t;
enum { LEDC_CHANNEL_0 = 0 }; enum { LEDC_TIMER_0 = 0 };
typedef enum { PIXFORMAT_JPEG = 4 } pixformat_t;
typedef enum { FRAMESIZE_QVGA = 5, FRAMESIZE_VGA = 8, FRAMESIZE_SVGA = 9, FRAMESIZE_UXGA = 13 } framesize_t;
typedef enum { CAMERA_FB_IN_PSRAM, CAMERA_FB_IN_DRAM } camera_fb_location_t;
typedef enum { CAMERA_GRAB_WHEN_EMPTY, CAMERA_GRAB_LATEST } camera_grab_mode_t;
typedef struct {
  int pin_pwdn, pin_reset, pin_xclk, pin_sccb_sda, pin_sccb_scl, pin_sscb_sda, pin_sscb_scl;
  int pin_d7, pin_d6, pin_d5, pin_d4, pin_d3, pin_d2, pin_d1, pin_d0, pin_vsync, pin_href, pin_pclk;
  int xclk_freq_hz; int ledc_timer; int ledc_channel; pixformat_t pixel_format; framesize_t frame_size;
  int jpeg_quality; size_t fb_count; camera_fb_location_t fb_location; camera_grab_mode_t grab_mode; int sccb_i2c_port;
} camera_config_t;
typedef struct { uint8_t *buf; size_t len; size_t width, height; pixformat_t format; } camera_fb_t;
namespace sim { extern bool camInitOk, camPsram, camFbFail; extern size_t camJpegLen; extern int camFbOut; extern camera_config_t camLastCfg; }
esp_err_t esp_camera_init(const camera_config_t *c);
camera_fb_t *esp_camera_fb_get();
void esp_camera_fb_return(camera_fb_t *fb);
inline bool psramFound() { return sim::camPsram; }
