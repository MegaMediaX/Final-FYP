// C wrapper so Python can run the board's own fyp_core.h (built by sim/board.py with g++).
#include "../sketch/fyp_iot_client/fyp_core.h"

using namespace fyp;

extern "C" {
void *fyp_new(uint32_t now) { Controller *c = new Controller(); c->begin(now); return c; }
void fyp_free(void *p) { delete static_cast<Controller *>(p); }
void fyp_link_ok(void *p, uint32_t now) { static_cast<Controller *>(p)->linkOk(now); }

void fyp_tick(void *p, uint32_t now, float airT, float rh, float tavg, int co2, int warm, int soil) {
  static_cast<Controller *>(p)->tick(now, Inputs{airT, rh, tavg, co2, warm != 0, soil});
}

// Returns bit flags: 1 fan, 2 hum, 4 cool, 8 pump, 16 manual, 32 pump blocked.
int fyp_state(void *p) {
  Controller *c = static_cast<Controller *>(p);
  return c->fan | c->hum << 1 | c->cool << 2 | c->pump << 3 | c->manual << 4 | c->pumpBlocked << 5;
}
const char *fyp_fan_why(void *p) { return static_cast<Controller *>(p)->fanWhy; }
uint32_t fyp_manual_left(void *p, uint32_t now) { return static_cast<Controller *>(p)->manualLeftS(now); }

// Runs one "id,target,action,number" line. Returns the id (0 = unreadable) and the result.
uint32_t fyp_command(void *p, uint32_t now, const char *line, float airT, float rh, float tavg, int co2, int warm,
                     int soil, const char **result) {
  Command cmd;
  if (!parseCommand(line, cmd)) { *result = "bad_command"; return 0; }
  *result = static_cast<Controller *>(p)->command(now, cmd.target, cmd.action, cmd.number,
                                                  Inputs{airT, rh, tavg, co2, warm != 0, soil});
  return cmd.id;
}

int fyp_set_setpoints(void *p, const char *text) { return parseSetpoints(text, static_cast<Controller *>(p)->sp); }

int fyp_setpoint(void *p, int i, const char **name) {
  if (i < 0 || i >= SP_COUNT) { *name = nullptr; return 0; }
  *name = SP_FIELDS[i].name;
  return static_cast<Controller *>(p)->sp.*(SP_FIELDS[i].ptr);
}
}
