// Three-board host simulation: camera ESP32 (camerascode_controller.ino) + two ESP32-CAMs
// (camerascode_camera.ino), all REAL sketch code, each in its own namespace with its own
// UARTs, joined by byte-timed 115200-baud wires with bounded RX buffers (overflow = lost bytes).
#include "mock/sim_core.h"
#include <fstream>

namespace cam1 { HardwareSerial Serial(0);
#include CAM_SKETCH
}
namespace cam2 { HardwareSerial Serial(0);
#include CAM_SKETCH
}
namespace ctrl { HardwareSerial Serial(0); HardwareSerial Serial1(1); HardwareSerial Serial2(2);
#include CTRL_SKETCH
}
using namespace sim;

static const char *BOOT = "ets Jun  8 2016 00:22:57\r\n\r\nrst:0x1 (POWERON_RESET),boot:0x13 (SPI_FAST_FLASH_BOOT)\r\nconfigsip: 0, SPIWP:0xee\r\nclk_drv:0x00,q_drv:0x00,d_drv:0x00,cs0_drv:0x00,hd_drv:0x00,wp_drv:0x00\r\nmode:DIO, clock div:1\r\nload:0x3fff0030,len:1344\r\nentry 0x400805f0\r\n";

struct Img { std::string cam; size_t len; bool ok; };
// parse the laptop stream the way save_photos.py does: "IMG <cam> <len>\n" + len bytes
static std::vector<Img> parseLaptop(const std::string &s, std::string &text) {
  std::vector<Img> out; size_t i = 0;
  while (i < s.size()) {
    size_t e = s.find('\n', i); if (e == std::string::npos) { text += s.substr(i); break; }
    std::string line = s.substr(i, e - i); i = e + 1;
    if (line.rfind("IMG ", 0) == 0) {
      char cam[16]; unsigned long len = 0; sscanf(line.c_str(), "IMG %15s %lu", cam, &len);
      std::string body = s.substr(i, std::min(len, (unsigned long)(s.size() - i))); i += body.size();
      bool ok = body.size() == len && len >= 4 && (uint8_t)body[0] == 0xFF && (uint8_t)body[1] == 0xD8 && (uint8_t)body[len - 2] == 0xFF && (uint8_t)body[len - 1] == 0xD9;
      // compare with the generator pattern
      for (size_t k = 2; ok && k + 2 < len; k++) if ((uint8_t)body[k] != (uint8_t)(k * 31 + 7)) ok = false;
      out.push_back({cam, len, ok});
      text += line + "  [" + std::to_string(body.size()) + " bytes, " + (ok ? "intact" : "CORRUPT") + "]\n";
    } else text += line + "\n";
  }
  return out;
}

int main(int argc, char **argv) {
  std::string scn = argc > 1 ? argv[1] : "normal";
  size_t jpeg = 20000; bool cam2Present = true; int usbBaud = 115200; double sendAt = 4.0;
  if (scn == "large") jpeg = 60000;
  if (scn == "cam2_absent") cam2Present = false;
  if (scn == "fb_fail") camFbFail = true;
  if (scn == "early_c") sendAt = 1.6;
  camJpegLen = jpeg;
  // wiring: controller Serial2 <-> CAM1 UART0, controller Serial1 <-> CAM2 UART0
  ctrl::Serial2.peer = &cam1::Serial; cam1::Serial.peer = &ctrl::Serial2;
  if (cam2Present) { ctrl::Serial1.peer = &cam2::Serial; cam2::Serial.peer = &ctrl::Serial1; }
  ctrl::Serial.name = "USB";
  addCoroutine("cam1", []() { cam1::Serial.begin(115200); cam1::Serial.write((const uint8_t *)BOOT, strlen(BOOT)); cam1::setup(); for (;;) { cam1::loop(); delay(1); } });
  if (cam2Present) addCoroutine("cam2", []() { cam2::Serial.begin(115200); cam2::Serial.write((const uint8_t *)BOOT, strlen(BOOT)); cam2::setup(); for (;;) { cam2::loop(); delay(1); } });
  addBoard("ctrl", ctrl::setup, ctrl::loop, 200);
  addCoroutine("laptop", [=]() { delay((uint32_t)(sendAt * 1000)); ctrl::Serial.inject("c"); delay(30000); ctrl::Serial.inject("c"); });
  run(70ULL * 1000000ULL);
  std::string text; auto imgs = parseLaptop(ctrl::Serial.laptop, text);
  std::ofstream f("logs/link-" + scn + ".log");
  f << "scenario=" << scn << " jpeg=" << jpeg << " cam2Present=" << cam2Present << "\n";
  f << "controller RX overflow drops: Serial2(CAM1)=" << ctrl::Serial2.dropped << " Serial1(CAM2)=" << ctrl::Serial1.dropped << "\n";
  f << "camera config: fb_location=" << camLastCfg.fb_location << " frame=" << camLastCfg.frame_size << " grab_mode(raw)=" << camLastCfg.grab_mode << " sccb_i2c_port(raw)=" << camLastCfg.sccb_i2c_port << "\n";
  f << "--- laptop view ---\n" << text;
  int intact = 0; for (auto &i : imgs) intact += i.ok;
  printf("%s: images=%zu intact=%d dropsCAM1=%llu dropsCAM2=%llu\n", scn.c_str(), imgs.size(), intact, (unsigned long long)ctrl::Serial2.dropped, (unsigned long long)ctrl::Serial1.dropped);
  f << "RESULT images=" << imgs.size() << " intact=" << intact << "\n";
  return 0;
}
