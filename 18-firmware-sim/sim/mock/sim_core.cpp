// Discrete-event core for the host simulation: each board (and the scenario script)
// runs as a coroutine (ucontext). delay()/blocking calls yield; the scheduler always
// resumes the coroutine with the earliest wake time, so several boards share one clock.
#include "sim_core.h"
#include <ucontext.h>

namespace sim {
uint64_t nowUs = 0;
uint32_t millisOffset = 0;
std::vector<PinEvent> pinLog;
int pinMode_[40];
int pinLevel[40];
std::function<int(int)> analogSource = [](int) { return 0; };
std::function<int(int)> digitalSource = [](int) { return 1; };
int dsCount = 2; float dsTemp[4] = {22, 22, 22, 22}; int dsRequests = 0;
float dhtT = 22, dhtH = 88; int dhtReads = 0;
bool i2cPresent = true;
bool camInitOk = true, camPsram = true, camFbFail = false; size_t camJpegLen = 20000; int camFbOut = 0;
camera_config_t camLastCfg;

static std::vector<HardwareSerial *> &uartList() { static std::vector<HardwareSerial *> v; return v; }
#define uarts uartList()
void registerUart(HardwareSerial *u) { uarts.push_back(u); }

struct Co { std::string name; std::function<void()> fn; uint64_t wake = 0; ucontext_t ctx; std::vector<char> stack; bool done = false; };
static std::vector<Co *> cos;
static Co *current = nullptr;
static ucontext_t schedCtx;
static uint64_t endUs = 0;

static void deliverUntil(uint64_t t) {
  // move time forward through every wire event up to t
  while (true) {
    uint64_t next = t;
    for (auto *u : uarts) if (!u->wire.empty() && u->wire.front().at < next) next = u->wire.front().at;
    if (next > nowUs) nowUs = next;
    for (auto *u : uarts) u->deliver(nowUs);
    if (next >= t) break;
  }
}

void advanceUs(uint64_t us) {
  if (!current) { deliverUntil(nowUs + us); return; }
  current->wake = nowUs + us;
  swapcontext(&current->ctx, &schedCtx);
}

static void trampoline(int idx) { Co *c = cos[idx]; c->fn(); c->done = true; swapcontext(&c->ctx, &schedCtx); }

void addCoroutine(const std::string &name, std::function<void()> fn) {
  Co *c = new Co; c->name = name; c->fn = fn; c->wake = nowUs; c->stack.resize(1 << 20);
  getcontext(&c->ctx); c->ctx.uc_stack.ss_sp = c->stack.data(); c->ctx.uc_stack.ss_size = c->stack.size(); c->ctx.uc_link = nullptr;
  cos.push_back(c);
  makecontext(&c->ctx, (void (*)())trampoline, 1, (int)(cos.size() - 1));
}

void addBoard(const std::string &name, void (*setupFn)(), void (*loopFn)(), uint64_t loopCostUs) {
  addCoroutine(name, [=]() { setupFn(); for (;;) { loopFn(); advanceUs(loopCostUs); } });
}

void run(uint64_t untilUs) {
  endUs = untilUs;
  while (true) {
    Co *best = nullptr;
    for (auto *c : cos) if (!c->done && (!best || c->wake < best->wake)) best = c;
    if (!best || best->wake >= endUs) { deliverUntil(endUs); break; }
    deliverUntil(best->wake);
    current = best;
    swapcontext(&schedCtx, &best->ctx);
    current = nullptr;
  }
}
}  // namespace sim

// ------------------------------------------------------------------ pins
void pinMode(uint8_t pin, uint8_t mode) {
  sim::pinMode_[pin] = mode; sim::pinLog.push_back({sim::nowUs, pin, mode, -1});
}
void digitalWrite(uint8_t pin, uint8_t val) {
  sim::pinLevel[pin] = val ? 1 : 0; sim::pinLog.push_back({sim::nowUs, pin, -1, val ? 1 : 0});
}
int digitalRead(uint8_t pin) { return sim::pinMode_[pin] == OUTPUT ? sim::pinLevel[pin] : sim::digitalSource(pin); }
int analogRead(uint8_t pin) { sim::advanceUs(10); return sim::analogSource(pin); }

// ------------------------------------------------------------------ camera
static std::vector<uint8_t> fakeJpeg;
static camera_fb_t fakeFb;
esp_err_t esp_camera_init(const camera_config_t *c) { sim::camLastCfg = *c; return sim::camInitOk ? ESP_OK : ESP_FAIL; }
camera_fb_t *esp_camera_fb_get() {
  sim::advanceUs(100000);  // ~100 ms per frame
  if (sim::camFbFail || sim::camFbOut > 0) return nullptr;  // fb_count = 1: second get without return fails
  fakeJpeg.assign(sim::camJpegLen, 0x55);
  if (sim::camJpegLen >= 4) { fakeJpeg[0] = 0xFF; fakeJpeg[1] = 0xD8; fakeJpeg[sim::camJpegLen - 2] = 0xFF; fakeJpeg[sim::camJpegLen - 1] = 0xD9; }
  for (size_t i = 2; i + 2 < fakeJpeg.size(); i++) fakeJpeg[i] = (uint8_t)(i * 31 + 7);  // includes '\n' bytes on purpose
  fakeFb.buf = fakeJpeg.data(); fakeFb.len = fakeJpeg.size(); sim::camFbOut++;
  return &fakeFb;
}
void esp_camera_fb_return(camera_fb_t *) { sim::camFbOut = 0; }
TwoWire Wire;
HardwareSerial Serial(0);
HardwareSerial Serial1(1);
HardwareSerial Serial2(2);
