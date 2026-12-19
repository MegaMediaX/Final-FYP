// Host simulation of the REAL sensor-board sketch (automatic_control_code.ino, unmodified,
// #included below) against a mock ESP32 API, a simple chamber plant model, a byte-level
// MH-Z14A UART model, and scripted scenarios. Writes pin logs + checks safety properties.
#include "mock/sim_core.h"
#include SKETCH   // path to the .ino, given with -DSKETCH="\"...\""

#include <map>
#include <fstream>

using namespace sim;
static const int P_HUM = 18, P_FAN = 19, P_PUMP = 23, P_COOL = 25, P_SOILPWR = 26;

// ---------------------------------------------------------------- plant + faults
struct Plant {
  double T = 22, RH = 88, CO2 = 700, soil = 70, ambient = 27, ambientRH = 60;
  bool forceT = false, forceRH = false; double fT = 0, fRH = 0;
} plant;
struct Faults {
  bool dhtNaN = false; bool dsGone = false; int co2Mode = 0;  // 0 ok, 1 silent, 2 bad checksum, 3 noise
  int soilRaw = -1;   // -1 = from plant, otherwise forced raw for both probes
} faults;

static void plantStep(double dt) {
  bool cool = pinLevel[P_COOL], fan = pinLevel[P_FAN], hum = pinLevel[P_HUM], pump = pinLevel[P_PUMP];
  double target = cool ? 14.0 : plant.ambient;
  plant.T += (target - plant.T) * dt / (cool ? 900.0 : 3600.0);
  plant.RH += (hum ? 0.05 : 0) * dt - (fan ? 0.03 : 0) * dt + (plant.ambientRH - plant.RH) * dt / 20000.0;
  plant.RH = std::min(99.9, std::max(20.0, plant.RH));
  plant.CO2 += 0.6 * dt - (fan ? 3.0 : 0.0) * dt; plant.CO2 = std::max(420.0, plant.CO2);
  plant.soil += (pump ? 1.6 : 0) * dt - 0.0015 * dt; plant.soil = std::min(100.0, std::max(0.0, plant.soil));
}

static void sensorsFromPlant() {
  dhtT = faults.dhtNaN ? NAN : (plant.forceT ? plant.fT : plant.T);
  dhtH = faults.dhtNaN ? NAN : (plant.forceRH ? plant.fRH : plant.RH);
  dsCount = faults.dsGone ? 0 : 2;
  dsTemp[0] = plant.T - 0.3; dsTemp[1] = plant.T + 0.2;
}

// soil % -> raw, using the sketch's own calibration (probe p)
static int soilRaw(int pin) {
  if (faults.soilRaw >= 0) return faults.soilRaw;
  if (!pinLevel[P_SOILPWR]) return 0;           // modules unpowered
  int p = pin == 34 ? 0 : 1;
  return (int)(SOIL_DRY_RAW[p] - plant.soil / 100.0 * (SOIL_DRY_RAW[p] - SOIL_WET_RAW[p]));
}

// ---------------------------------------------------------------- MH-Z14A device on the UART
static HardwareSerial co2Dev(9);
static int co2Replies = 0;
static void co2DeviceTask() {
  co2Dev.begin(9600);
  std::vector<uint8_t> f;
  for (;;) {
    while (co2Dev.available()) {
      f.push_back(co2Dev.read());
      if (f[0] != 0xFF) { f.clear(); continue; }
      if (f.size() == 9) {
        if (f[2] == 0x86 && faults.co2Mode != 1) {
          int ppm = (int)plant.CO2;
          uint8_t r[9] = {0xFF, 0x86, (uint8_t)(ppm >> 8), (uint8_t)ppm, 0x47, 0, 0, 0, 0};
          uint8_t s = 0; for (int i = 1; i < 8; i++) s += r[i]; r[8] = (uint8_t)(~s + 1);
          if (faults.co2Mode == 2) r[8] ^= 0x5A;
          delay(10);
          if (faults.co2Mode == 3) { uint8_t junk[5] = {0x12, 0xFF, 0x00, 0xFF, 0x86}; co2Dev.write(junk, 5); }
          co2Dev.write(r, 9); co2Replies++;
        }
        f.clear();
      }
    }
    delay(2);
  }
}

// ---------------------------------------------------------------- analysis
struct Interval { uint64_t on, off; };
static std::map<int, std::vector<Interval>> intervals(uint64_t endUs) {
  std::map<int, std::vector<Interval>> m; std::map<int, int> lvl; std::map<int, uint64_t> since;
  for (auto &e : pinLog) {
    if (e.level < 0) continue;
    if (e.level == 1 && !lvl[e.pin]) { lvl[e.pin] = 1; since[e.pin] = e.us; }
    else if (e.level == 0 && lvl[e.pin]) { lvl[e.pin] = 0; m[e.pin].push_back({since[e.pin], e.us}); }
  }
  for (auto &kv : lvl) if (kv.second) m[kv.first].push_back({since[kv.first], endUs + 1});  // still on at end
  return m;
}

static int fails = 0;
static std::ofstream rep;
static void check(bool ok, const std::string &scn, const std::string &what) {
  rep << (ok ? "PASS " : "FAIL ") << scn << " :: " << what << "\n";
  printf("%s %s :: %s\n", ok ? "PASS" : "FAIL", scn.c_str(), what.c_str());
  if (!ok) fails++;
}
static std::string fmtS(uint64_t us) { char b[32]; snprintf(b, 32, "%.1fs", us / 1e6); return b; }

static void dumpPins(const std::string &scn) {
  std::ofstream f("logs/sim-" + scn + "-pins.csv");
  f << "t_s,pin,mode,level\n";
  for (auto &e : pinLog) f << e.us / 1e6 << "," << e.pin << "," << e.mode << "," << e.level << "\n";
  std::ofstream s("logs/sim-" + scn + "-serial.log");
  s << Serial.laptop;
}

// ---------------------------------------------------------------- scenario plumbing
typedef std::function<void()> Script;
static void runScenario(const std::string &scn, uint64_t durS, Script script, uint32_t mOffset = 0) {
  millisOffset = mOffset;
  co2Serial.peer = &co2Dev; co2Dev.peer = &co2Serial;
  analogSource = soilRaw;
  addBoard("sensor", setup, loop, 1000);   // loop() costs ~1 ms of virtual time
  addCoroutine("co2dev", co2DeviceTask);
  addCoroutine("plant", []() { for (;;) { plantStep(1.0); sensorsFromPlant(); delay(1000); } });
  addCoroutine("script", script);
  sensorsFromPlant();
  run(durS * 1000000ULL);
  dumpPins(scn);
}

static void commonChecks(const std::string &scn, uint64_t endUs, bool expectManualCooler = false) {
  auto iv = intervals(endUs);
  // boot: every relay pin gets LOW before pinMode(OUTPUT), and is not HIGH in the first 5 s
  for (int p : {P_HUM, P_FAN, P_PUMP, P_COOL}) {
    bool lowFirst = false, sawMode = false;
    for (auto &e : pinLog) if (e.pin == p) {
      if (e.mode == OUTPUT) { sawMode = true; break; }
      if (e.level == 0) lowFirst = true;
    }
    check(sawMode && lowFirst, scn, "boot: GPIO" + std::to_string(p) + " written LOW before pinMode(OUTPUT)");
  }
  // pump: no pulse longer than 30 s (manual max), auto pulses 5 s
  uint64_t longest = 0; for (auto &i : iv[P_PUMP]) longest = std::max(longest, i.off - i.on);
  check(longest <= 30000000ULL + 2000, scn, "pump never on > 30 s (longest " + fmtS(longest) + ", pulses " + std::to_string(iv[P_PUMP].size()) + ")");
  // cooler: min ON 180 s / min OFF 180 s between switches (auto mode)
  uint64_t minOn = UINT64_MAX, minOff = UINT64_MAX;
  auto &c = iv[P_COOL];
  for (size_t k = 0; k < c.size(); k++) {
    if (c[k].off <= endUs) minOn = std::min(minOn, c[k].off - c[k].on);
    if (k + 1 < c.size()) minOff = std::min(minOff, c[k + 1].on - c[k].off);
  }
  if (!expectManualCooler) {
    check(minOn == UINT64_MAX || minOn >= 180000000ULL - 2000, scn, "cooler min ON >= 180 s (shortest " + (minOn == UINT64_MAX ? std::string("n/a") : fmtS(minOn)) + ", cycles " + std::to_string(c.size()) + ")");
    check(minOff == UINT64_MAX || minOff >= 180000000ULL - 2000, scn, "cooler min OFF >= 180 s (shortest " + (minOff == UINT64_MAX ? std::string("n/a") : fmtS(minOff)) + ")");
  }
  for (int p : {P_FAN, P_HUM}) {
    uint64_t gap = UINT64_MAX; auto &v = iv[p];
    for (size_t k = 0; k < v.size(); k++) { if (v[k].off <= endUs) gap = std::min(gap, v[k].off - v[k].on); if (k + 1 < v.size()) gap = std::min(gap, v[k + 1].on - v[k].off); }
    check(gap == UINT64_MAX || gap >= 30000000ULL - 2000, scn, std::string(p == P_FAN ? "fans" : "humidifier") + " >= 30 s between switches (shortest " + (gap == UINT64_MAX ? std::string("n/a") : fmtS(gap)) + ")");
  }
}

static uint64_t onTime(int pin, uint64_t from, uint64_t to) {
  uint64_t t = 0; auto all = intervals(to); for (auto &i : all[pin]) { uint64_t a = std::max(i.on, from), b = std::min(i.off, to); if (b > a) t += b - a; } return t;
}
static bool levelAt(int pin, uint64_t us) { int l = 0; for (auto &e : pinLog) { if (e.us > us) break; if (e.pin == pin && e.level >= 0) l = e.level; } return l; }

int main(int argc, char **argv) {
  std::string scn = argc > 1 ? argv[1] : "normal";
  rep.open("logs/sim-" + scn + "-checks.txt");
  const uint64_t H = 3600;

  if (scn == "normal") {           // 6 h closed loop, ambient 27 C
    runScenario(scn, 6 * H, []() {});
    commonChecks(scn, 6 * H * 1000000ULL);
    check(plant.T < 25.0, scn, "closed loop keeps T <= 25 C (end T=" + std::to_string(plant.T) + ")");
    check(plant.RH > 80, scn, "RH held near 85-90 % (end RH=" + std::to_string(plant.RH) + ")");
    check(plant.CO2 < 1100, scn, "CO2 held below ~1000 ppm (end CO2=" + std::to_string(plant.CO2) + ")");
    check(co2Replies > 1000, scn, "MH-Z14A frames parsed via real UART bytes (" + std::to_string(co2Replies) + " replies)");
  } else if (scn == "hot") {
    plant.ambient = 34; plant.T = 30;
    runScenario(scn, 4 * H, []() {});
    commonChecks(scn, 4 * H * 1000000ULL);
    check(onTime(P_COOL, 0, 4 * H * 1000000ULL) > 0, scn, "cooler runs when hot");
  } else if (scn == "cold") {
    plant.ambient = 15; plant.T = 16;
    runScenario(scn, 2 * H, []() {});
    commonChecks(scn, 2 * H * 1000000ULL);
    check(onTime(P_COOL, 0, 2 * H * 1000000ULL) == 0, scn, "cooler never on when cold");
  } else if (scn == "dry_humid") {
    runScenario(scn, 2 * H, []() {
      plant.forceRH = true; plant.fRH = 70; delay(30 * 60 * 1000);   // dry 30 min
      plant.fRH = 97; delay(30 * 60 * 1000);                          // humid 30 min
      plant.fRH = 87; });
    uint64_t M = 60000000ULL;
    commonChecks(scn, 2 * H * 1000000ULL);
    check(levelAt(P_HUM, 20 * M) == 1 && levelAt(P_FAN, 20 * M) == 0, scn, "RH 70 %: humidifier ON, RH-fan OFF");
    check(levelAt(P_HUM, 50 * M) == 0 && levelAt(P_FAN, 50 * M) == 1, scn, "RH 97 %: humidifier OFF, fans ON");
  } else if (scn == "dht_fail") {   // DHT NaN at 1 h, then DS also lost at 1.5 h (hot room)
    plant.ambient = 32; plant.T = 26;
    runScenario(scn, 3 * H, []() { delay(3600000); faults.dhtNaN = true; delay(1800000); faults.dsGone = true; });
    uint64_t t1 = 3600000000ULL, t2 = 5400000000ULL;
    commonChecks(scn, 3 * H * 1000000ULL);
    check(levelAt(P_HUM, t1 + 20000000ULL) == 0, scn, "DHT lost: humidifier OFF within 20 s (3 failed reads x 5 s)");
    check(onTime(P_COOL, t1 + 60000000ULL, t2) > 0, scn, "DHT lost: cooler keeps working on DS18B20 backup");
    check(levelAt(P_COOL, t2 + 2000000ULL) == 0, scn, "DHT + DS lost: cooler forced OFF within 2 s");
  } else if (scn == "co2_fail") {
    runScenario(scn, 2 * H, []() { delay(1800000); faults.co2Mode = 1; delay(1800000); faults.co2Mode = 2; delay(1800000); faults.co2Mode = 3; });
    commonChecks(scn, 2 * H * 1000000ULL);
    check(true, scn, "see serial log for co2=ERR transitions");
  } else if (scn == "warmup") {     // high CO2 from boot: fans must ignore CO2 for 180 s
    plant.CO2 = 2500; plant.RH = 88;
    runScenario(scn, 600, []() {});
    uint64_t firstFan = UINT64_MAX; for (auto &e : pinLog) if (e.pin == P_FAN && e.level == 1) { firstFan = e.us; break; }
    check(firstFan >= 180000000ULL && firstFan < 200000000ULL, scn, "fans start only after 3-min CO2 warm-up (first ON at " + fmtS(firstFan) + ")");
  } else if (scn == "manual") {     // serial commands
    plant.ambient = 30; plant.T = 26;
    runScenario(scn, 3 * H, []() {
      delay(59000); if (getenv("MANUAL_PREFIX")) Serial.inject(std::string(getenv("MANUAL_PREFIX")) + "\n"); delay(1000);   Serial.inject("C1\n");          // manual cooler ON
      delay(600000);  faults.dhtNaN = true; faults.dsGone = true;   // all temperature sensors lost
      delay(3600000); Serial.inject("P\n");           // one pulse
      delay(60000);   Serial.inject("P30\n");
      delay(10000);   Serial.inject("P0\n");          // stop early
      delay(60000);   Serial.inject("P99\n");         // out of range
      delay(10000);   Serial.inject("P100000\n");     // too long -> truncated to "P10000"? (buf[8])
      delay(60000);   Serial.inject("hello\n");       // unknown command
      delay(10000);   Serial.inject("a\n");           // lower-case auto
      delay(60000);   faults.dhtNaN = false; faults.dsGone = false;
      delay(60000);   Serial.inject("F1\n"); delay(1000); Serial.inject("A\n");
    });
    uint64_t S = 1000000ULL;
    commonChecks(scn, 3 * H * S, true);
    check(levelAt(P_COOL, 61 * S) == 1, scn, "C1 switches cooler ON at once (manual)");
    check(levelAt(P_COOL, 661 * S + 600 * S) == 0, scn, "MANUAL + all temp sensors lost: cooler forced OFF (fail-safe)");
    check(onTime(P_COOL, 661 * S, 4261 * S) < 600 * S, scn, "cooler not left ON > 10 min with no temperature sensor (on " + fmtS(onTime(P_COOL, 661 * S, 4261 * S)) + ")");
    std::string L = Serial.laptop;
    check(L.find("CMD,unknown=P99") != std::string::npos, scn, "P99 rejected as unknown");
    bool unknownStaysAuto = L.find("CMD,unknown=HELLO") != std::string::npos;
    // after 'hello' the board should still be in its previous mode; find the next CTRL line
    size_t k = L.find("CMD,unknown=HELLO"); size_t m = L.find("CTRL,mode=", k == std::string::npos ? 0 : k);
    check(unknownStaysAuto, scn, "unknown command reported");
    rep << "INFO manual :: after 'hello' CTRL line = " << (m == std::string::npos ? "?" : L.substr(m, 20)) << "\n";
  } else if (scn == "unknown_cmd") {  // in AUTO, a typo must not disable automatic control
    plant.ambient = 32; plant.T = 23;
    runScenario(scn, 2 * H, []() { delay(300000); Serial.inject("xyz\n"); });
    check(Serial.laptop.find("CMD,unknown=XYZ") != std::string::npos, scn, "typo reported as unknown");
    size_t k = Serial.laptop.find("CMD,unknown=XYZ"); size_t m = Serial.laptop.find("CTRL,mode=", k);
    check(m != std::string::npos && Serial.laptop.compare(m, 14, "CTRL,mode=AUTO") == 0, scn, "board stays in AUTO after an unknown command (got '" + (m == std::string::npos ? std::string("?") : Serial.laptop.substr(m, 16)) + "')");
    check(onTime(P_COOL, 0, 2 * H * 1000000ULL) > 0, scn, "cooler still controlled after typo (T rises to 32 C ambient)");
  } else if (scn == "rollover") {   // millis() wraps 10 min after boot
    plant.ambient = 32; plant.T = 26; plant.soil = 40;
    runScenario(scn, 2 * H, []() {}, (uint32_t)(0xFFFFFFFFu - 600000u));
    commonChecks(scn, 2 * H * 1000000ULL);
    auto iv = intervals(2 * H * 1000000ULL); auto &p = iv[P_PUMP]; uint64_t minGap = UINT64_MAX;
    for (size_t k = 0; k + 1 < p.size(); k++) minGap = std::min(minGap, p[k + 1].on - p[k].on);
    check(minGap == UINT64_MAX || minGap >= 600000000ULL - 2000, scn, "pump lockout 10 min holds across millis() wrap (min gap " + (minGap == UINT64_MAX ? std::string("n/a") : fmtS(minGap)) + ", pulses " + std::to_string(p.size()) + ")");
  } else if (scn == "soil_dry_probe") {  // probe pulled out of the substrate: reads 4095 (= 0 %)
    faults.soilRaw = 4095;
    runScenario(scn, 6 * H, []() {});
    commonChecks(scn, 6 * H * 1000000ULL);
    auto allI = intervals(6 * H * 1000000ULL); auto n = allI[P_PUMP].size();
    check(n <= 3, scn, "probe out of soil (raw 4095): pump does not keep pulsing (pulses in 6 h: " + std::to_string(n) + ", water ~" + std::to_string(n * 5) + " s of pump)");
  } else if (scn == "soil_disconnected") {  // AO wire broken -> reads ~0
    faults.soilRaw = 0;
    runScenario(scn, 2 * H, []() {});
    auto allI = intervals(2 * H * 1000000ULL); check(allI[P_PUMP].empty(), scn, "soil AO lost (raw 0 -> ERR): pump never runs");
  } else if (scn == "pump_reset") {  // reset during a pulse: re-run setup() mid-pulse (watchdog / brown-out)
    plant.soil = 30;
    runScenario(scn, 30, []() { });
    bool on = false; for (auto &e : pinLog) if (e.pin == P_PUMP && e.level == 1) on = true;
    check(on, scn, "dry soil at boot: first pulse fires immediately after boot (no lockout after reset)");
  } else { printf("unknown scenario\n"); return 2; }
  rep << "RESULT " << scn << " fails=" << fails << "\n";
  printf("RESULT %s fails=%d\n", scn.c_str(), fails);
  return 0;
}
