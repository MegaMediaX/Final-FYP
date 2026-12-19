// fyp_core.h - control rules and command safety. No Arduino calls, so the simulator
// compiles this exact file on the laptop (sim/sim_core.cpp). Thresholds and timings follow
// automatic_control_code.ino, plus fixes 02, 04, 08, 10, 11, 12 of 09-firmware-review.
#pragma once
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

namespace fyp {

struct Setpoints {
  int co2_fan_on = 1000, co2_fan_off = 800, rh_fan_on = 95, rh_fan_off = 90,
      rh_hum_on = 85, rh_hum_off = 90, t_cool_on = 24, t_cool_off = 21, soil_pump_on = 60;
};

struct SpField { const char *name; int Setpoints::*ptr; int lo, hi; };
static const SpField SP_FIELDS[] = {
  {"co2_fan_on", &Setpoints::co2_fan_on, 600, 2000}, {"co2_fan_off", &Setpoints::co2_fan_off, 400, 1800},
  {"rh_fan_on", &Setpoints::rh_fan_on, 90, 99},      {"rh_fan_off", &Setpoints::rh_fan_off, 85, 97},
  {"rh_hum_on", &Setpoints::rh_hum_on, 70, 92},      {"rh_hum_off", &Setpoints::rh_hum_off, 75, 95},
  {"t_cool_on", &Setpoints::t_cool_on, 20, 25},      {"t_cool_off", &Setpoints::t_cool_off, 18, 23},
  {"soil_pump_on", &Setpoints::soil_pump_on, 30, 80}};
static const int SP_COUNT = sizeof(SP_FIELDS) / sizeof(SP_FIELDS[0]);

inline bool setpointsValid(const Setpoints &s) {
  for (int i = 0; i < SP_COUNT; i++) {
    int v = s.*(SP_FIELDS[i].ptr);
    if (v < SP_FIELDS[i].lo || v > SP_FIELDS[i].hi) return false;
  }
  return s.co2_fan_on - s.co2_fan_off >= 100 && s.rh_fan_on - s.rh_fan_off >= 2 &&
         s.rh_hum_off - s.rh_hum_on >= 2 && s.t_cool_on - s.t_cool_off >= 2;
}

// NaN (floats) or -1 (ints) = no valid reading.
struct Inputs { float airT, rh, tavg; int co2; bool co2Warm; int soil; };

const uint32_t COOLER_MIN_MS = 180000, FAN_HUM_MIN_MS = 30000, MANUAL_FAN_HUM_MIN_MS = 5000,
               PUMP_PULSE_MS = 5000, PUMP_LOCKOUT_MS = 600000, PUMP_MANUAL_GAP_MS = 60000,
               PUMP_BUDGET_WINDOW_MS = 3600000, PUMP_BUDGET_MS = 60000, LINK_LOST_MS = 60000;
const int MANUAL_MIN_S = 30, MANUAL_MAX_S = 900, PUMP_MAX_S = 30;
const uint8_t PUMP_MAX_NO_RISE = 2;
const float MANUAL_MIN_TEMP_C = 18.0f, MANUAL_MAX_RH = 98.0f;

// All time differences use unsigned subtraction, so millis() wrap-around is safe.
class Controller {
 public:
  Setpoints sp;
  bool fan = false, hum = false, cool = false, pump = false, manual = false, pumpBlocked = false;
  const char *fanWhy = "-";

  // Call once at boot: relays off; boot counts as a cooler switch and a pump pulse.
  void begin(uint32_t now) {
    fan = hum = cool = pump = manual = pumpBlocked = false;
    fanAt_ = humAt_ = now - FAN_HUM_MIN_MS;
    coolAt_ = now;
    pumpLast_ = now;
    pumpEnd_ = now - PUMP_MANUAL_GAP_MS;
    noRise_ = 0; soilAtPulse_ = -1; budgetStart_ = now; budgetUsed_ = 0; fanWhy = "-";
  }

  uint32_t manualLeftS(uint32_t now) const {
    if (!manual || now - manualStart_ >= manualMs_) return 0;
    return (manualMs_ - (now - manualStart_) + 999) / 1000;
  }

  // Call on every answer from the server.
  void linkOk(uint32_t now) { linkAt_ = now; }

  void toAuto() { manual = false; }

  // Manual mode entered from the USB serial console is not tied to the network.
  void toManual(uint32_t now, int seconds, bool fromNetwork) {
    manual = true; manualNet_ = fromNetwork; manualStart_ = now; linkAt_ = now;
    manualMs_ = (uint32_t)seconds * 1000UL;
  }

  void tick(uint32_t now, const Inputs &in) {
    if (pump && now - pumpStart_ >= pumpMs_) stopPump(now);
    if (manual && (now - manualStart_ >= manualMs_ || (manualNet_ && now - linkAt_ >= LINK_LOST_MS))) {
      stopPump(now);
      toAuto();
    }
    float t = !isnan(in.airT) ? in.airT : in.tavg;
    if (manual) {  // cut-offs that stay active in MANUAL
      if (isnan(t) || t < MANUAL_MIN_TEMP_C) setCool(false, now);
      if (isnan(in.rh) || in.rh >= MANUAL_MAX_RH) setHum(false, now);
      fanWhy = "-";
      return;
    }
    autoFans(now, in);
    autoHum(now, in);
    autoCool(now, t);
    autoPump(now, in);
  }

  // target: fan|hum|cool|pump|mode. Returns "ok" or the refusal reason of API.md.
  const char *command(uint32_t now, const char *target, const char *action, long number, const Inputs &in) {
    bool on = !strcmp(action, "on"), off = !strcmp(action, "off");
    if (!strcmp(target, "mode")) {
      if (!strcmp(action, "auto")) { stopPump(now); toAuto(); return "ok"; }
      if (strcmp(action, "manual") || number < MANUAL_MIN_S || number > MANUAL_MAX_S) return "bad_command";
      toManual(now, (int)number, true);
      return "ok";
    }
    if (!manual) return "not_manual";
    float t = !isnan(in.airT) ? in.airT : in.tavg;
    if (!strcmp(target, "pump")) {
      if (off) { stopPump(now); return "ok"; }
      if (strcmp(action, "pulse") || number < 1 || number > PUMP_MAX_S) return "bad_command";
      return manualPulse(now, (uint32_t)number * 1000UL, in);
    }
    if (!on && !off) return "bad_command";
    if (!strcmp(target, "fan")) {
      if (on && !fan && now - fanAt_ < MANUAL_FAN_HUM_MIN_MS) return "min_off_time";
      setFan(on, now);
    } else if (!strcmp(target, "hum")) {
      if (on && isnan(in.rh)) return "no_sensor";
      if (on && in.rh >= MANUAL_MAX_RH) return "too_wet";
      if (on && !hum && now - humAt_ < MANUAL_FAN_HUM_MIN_MS) return "min_off_time";
      setHum(on, now);
    } else if (!strcmp(target, "cool")) {
      if (on && isnan(t)) return "no_sensor";
      if (on && t < MANUAL_MIN_TEMP_C) return "too_cold";
      if (on && !cool && now - coolAt_ < COOLER_MIN_MS) return "min_off_time";
      setCool(on, now);
    } else {
      return "bad_command";
    }
    return "ok";
  }

 private:
  uint32_t fanAt_ = 0, humAt_ = 0, coolAt_ = 0, pumpStart_ = 0, pumpMs_ = 0, pumpLast_ = 0, pumpEnd_ = 0,
           manualStart_ = 0, manualMs_ = 0, linkAt_ = 0, budgetStart_ = 0, budgetUsed_ = 0;
  int soilAtPulse_ = -1;
  uint8_t noRise_ = 0;
  bool manualNet_ = false;

  void setFan(bool on, uint32_t now) { if (on != fan) { fan = on; fanAt_ = now; } }
  void setHum(bool on, uint32_t now) { if (on != hum) { hum = on; humAt_ = now; } }
  void setCool(bool on, uint32_t now) { if (on != cool) { cool = on; coolAt_ = now; } }
  void stopPump(uint32_t now) { if (pump) { pump = false; pumpEnd_ = now; } }
  void startPump(uint32_t now, uint32_t ms) { pump = true; pumpStart_ = now; pumpMs_ = ms; pumpLast_ = now; }

  const char *manualPulse(uint32_t now, uint32_t ms, const Inputs &in) {
    if (pump) return "pump_busy";
    if (in.soil < 0) return "no_sensor";
    if (in.soil >= 95) return "too_wet";
    if (now - pumpEnd_ < PUMP_MANUAL_GAP_MS) return "pump_gap";
    if (now - budgetStart_ >= PUMP_BUDGET_WINDOW_MS) { budgetStart_ = now; budgetUsed_ = 0; }
    if (budgetUsed_ + ms > PUMP_BUDGET_MS) return "pump_budget";
    budgetUsed_ += ms;  // the whole pulse is charged, even if stopped early
    startPump(now, ms);
    return "ok";
  }

  void autoFans(uint32_t now, const Inputs &in) {
    bool co2Valid = in.co2 >= 0 && !in.co2Warm, rhValid = !isnan(in.rh);
    bool co2High = co2Valid && (fan ? in.co2 >= sp.co2_fan_off : in.co2 > sp.co2_fan_on);
    bool rhHigh = rhValid && (fan ? in.rh >= sp.rh_fan_off : in.rh > sp.rh_fan_on);
    bool want = co2High || rhHigh;
    fanWhy = co2High ? (rhHigh ? "CO2+RH" : "CO2") : (rhHigh ? "RH" : "-");
    if (now - fanAt_ >= FAN_HUM_MIN_MS || (!co2Valid && !rhValid)) setFan(want, now);
  }

  void autoHum(uint32_t now, const Inputs &in) {
    if (isnan(in.rh)) { setHum(false, now); return; }
    if (now - humAt_ < FAN_HUM_MIN_MS) return;
    if (!hum && in.rh < sp.rh_hum_on) setHum(true, now);
    else if (hum && in.rh >= sp.rh_hum_off) setHum(false, now);
  }

  void autoCool(uint32_t now, float t) {
    if (isnan(t)) { setCool(false, now); return; }
    if (now - coolAt_ < COOLER_MIN_MS) return;
    if (!cool && t > sp.t_cool_on) setCool(true, now);
    else if (cool && t <= sp.t_cool_off) setCool(false, now);
  }

  void autoPump(uint32_t now, const Inputs &in) {
    // A block is cleared only by a measured rise (or a restart), never by changing a set point.
    bool rose = soilAtPulse_ >= 0 && in.soil >= soilAtPulse_ + 3;
    if (pumpBlocked ? rose : in.soil >= sp.soil_pump_on) { noRise_ = 0; soilAtPulse_ = -1; pumpBlocked = false; }
    if (pumpBlocked || pump || in.soil < 0 || in.soil >= sp.soil_pump_on || now - pumpLast_ < PUMP_LOCKOUT_MS) return;
    bool noRise = soilAtPulse_ >= 0 && in.soil < soilAtPulse_ + 3;
    if (noRise && noRise_ >= PUMP_MAX_NO_RISE) { pumpBlocked = true; return; }
    noRise_ = noRise ? noRise_ + 1 : 0;
    soilAtPulse_ = in.soil;
    startPump(now, PUMP_PULSE_MS);
  }
};

struct Command { uint32_t id; char target[6]; char action[8]; long number; };

// Parse one "id,target,action,number" line (the text after "cmd=").
inline bool parseCommand(const char *s, Command &c) {
  char *end;
  c.id = (uint32_t)strtoul(s, &end, 10);
  if (end == s || *end != ',' || c.id == 0) return false;
  const char *p = end + 1, *q = strchr(p, ',');
  if (!q || q == p || (size_t)(q - p) >= sizeof(c.target)) return false;
  memcpy(c.target, p, q - p); c.target[q - p] = 0;
  p = q + 1; q = strchr(p, ',');
  if (!q || q == p || (size_t)(q - p) >= sizeof(c.action)) return false;
  memcpy(c.action, p, q - p); c.action[q - p] = 0;
  c.number = strtol(q + 1, &end, 10);
  return end != q + 1 && *end == 0;
}

// Parse "name:int,..." (the text after "sp="). All-or-nothing; false leaves sp unchanged.
inline bool parseSetpoints(const char *s, Setpoints &sp) {
  Setpoints next = sp;
  while (*s) {
    const char *colon = strchr(s, ':');
    if (!colon) return false;
    int i = 0;
    for (; i < SP_COUNT; i++)
      if (strlen(SP_FIELDS[i].name) == (size_t)(colon - s) && !strncmp(SP_FIELDS[i].name, s, colon - s)) break;
    if (i == SP_COUNT) return false;
    char *end;
    long v = strtol(colon + 1, &end, 10);
    if (end == colon + 1 || (*end && *end != ',') || v < 0 || v > 100000) return false;
    next.*(SP_FIELDS[i].ptr) = (int)v;
    s = *end ? end + 1 : end;
  }
  if (!setpointsValid(next)) return false;
  sp = next;
  return true;
}

}  // namespace fyp
