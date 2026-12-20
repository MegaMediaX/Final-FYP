"""SQLite storage and the server's state rules (commands, alarms, set points, mold results)."""
import json
import sqlite3
import threading
import time

from validate import DEFAULT_SETPOINTS

OFFLINE_AFTER_S = 30
COMMAND_TTL_S = 30
HISTORY_EVERY_S = 5
NUMERIC = ("airT", "rh", "co2", "soil", "soil1", "soil2", "t1", "t2", "tavg")
FLAGS = ("fan", "hum", "cool", "pump", "mode")
ALARM_TEXT = {
    "BOARD_OFFLINE": "No message from the board for 30 s or more.",
    "STALE": "The board's readings are old.",
    "MANUAL_MODE": "Manual mode: automatic control is paused.",
    "PUMP_BLOCKED": "Pump stopped: watering did not raise soil moisture. Check the probe.",
    "SENSOR_ERR": "A sensor has no reading.",
    "WATER_LOW": "The water tank is low. Please fill it.",
    "REBOOTED": "The board restarted recently.",
    "T_HIGH": "Air temperature above 25 C.",
    "T_LOW": "Air temperature below 18 C.",
    "CO2_HIGH": "CO2 above 1000 ppm.",
    "RH_HIGH": "Humidity above 90 %.",
    "RH_LOW": "Humidity below 85 %.",
    "CO2_WARMUP": "CO2 sensor is warming up.",
    "MOLD_SUSPECT": "The mold check flagged a change. Please look at the crop.",
}
SCHEMA = """
CREATE TABLE IF NOT EXISTS samples(t REAL NOT NULL, data TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS samples_t ON samples(t);
CREATE TABLE IF NOT EXISTS commands(id INTEGER PRIMARY KEY, target TEXT, action TEXT, number INTEGER,
  state TEXT, result TEXT, created REAL, expires REAL, boot TEXT);
CREATE TABLE IF NOT EXISTS alarms(id INTEGER PRIMARY KEY, code TEXT, level TEXT, raised REAL, cleared REAL);
CREATE TABLE IF NOT EXISTS mold(id INTEGER PRIMARY KEY, t REAL, data TEXT);
CREATE TABLE IF NOT EXISTS boots(boot TEXT PRIMARY KEY, counter INTEGER);
CREATE TABLE IF NOT EXISTS kv(k TEXT PRIMARY KEY, v TEXT);
"""


class Refused(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def iso(t: float) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


class Store:
    def __init__(self, path: str, clock=time.time, retain_days: int = 30):
        self.clock = clock
        self.retain_s = retain_days * 86400
        self.lock = threading.RLock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.executescript(SCHEMA)
        self.started = clock()
        self.last = None  # last accepted sync, in memory: a restarted server starts "offline"
        self.last_t = 0.0
        self.history_t = 0.0

    def close(self) -> None:
        with self.lock:
            self.db.close()

    def _rows(self, sql: str, args=()) -> list:
        return self.db.execute(sql, args).fetchall()

    def online(self) -> bool:
        return self.last is not None and self.clock() - self.last_t < OFFLINE_AFTER_S

    # ---- set points ----
    def desired(self) -> dict:
        with self.lock:
            rows = self._rows("SELECT v FROM kv WHERE k='setpoints'")
            return json.loads(rows[0][0]) if rows else dict(DEFAULT_SETPOINTS)

    def set_desired(self, merge) -> None:
        """merge(current) returns the new set points or raises."""
        with self.lock, self.db:
            self.db.execute("INSERT OR REPLACE INTO kv VALUES('setpoints', ?)",
                            (json.dumps(merge(self.desired())),))

    def reported(self):
        return self.last["setpoints"] if self.last else None

    # ---- commands ----
    def _expire(self) -> None:
        now = self.clock()
        self.db.execute("UPDATE commands SET state='expired' WHERE state='queued' AND expires<=?", (now,))
        self.db.execute("UPDATE commands SET state='unconfirmed' WHERE state='sent' AND expires<=?", (now,))

    @staticmethod
    def _command_json(row) -> dict:
        cid, target, action, number, state, result, created, expires = row[:8]
        out = {"id": cid, "actuator": target, "action": action, "seconds": number if action == "pulse" else None,
               "state": state, "result": result, "created_at": iso(created), "expires_at": iso(expires)}
        if action == "manual":
            out["duration_s"] = number
        return out

    def commands(self, limit: int = 20, cid: int = None) -> list:
        with self.lock, self.db:
            self._expire()
            if cid is not None:
                rows = self._rows("SELECT * FROM commands WHERE id=?", (cid,))
            else:
                rows = self._rows("SELECT * FROM commands ORDER BY id DESC LIMIT ?", (limit,))
            return [self._command_json(r) for r in rows]

    def pending(self) -> list:
        return [c for c in reversed(self.commands(100)) if c["state"] in ("queued", "sent")]

    def add_command(self, target: str, action: str, number: int) -> dict:
        with self.lock:
            if not self.online():
                raise Refused("board_offline", "The board is offline. Nothing was sent.")
            if not self.last["remote"]:
                raise Refused("remote_disabled", "Remote commands are switched off on the board.")
            waiting = self.pending()
            stop = action in ("off", "auto")  # switching off is never refused for being busy
            if len(waiting) >= 8 and not stop:
                raise Refused("rate_limited", "Too many commands waiting.")
            if target != "mode":
                asked = [c["action"] for c in waiting if c["actuator"] == "mode"]
                manual = asked[-1] == "manual" if asked else self.last["status"]["control"]["mode"] == "MANUAL"
                if not manual:
                    raise Refused("not_manual", "Switch to MANUAL mode first.")
            now = self.clock()
            with self.db:
                # ids start from the clock so they keep rising even if the database is deleted
                newest = self._rows("SELECT MAX(id) FROM commands")[0][0] or 0
                cid = max(newest + 1, int(now))
                self.db.execute("INSERT INTO commands VALUES(?,?,?,?,'queued',NULL,?,?,NULL)",
                                (cid, target, action, number, now, now + COMMAND_TTL_S))
            return self.commands(cid=cid)[0]

    # ---- board ----
    def accept_counter(self, boot: str, counter: int) -> bool:
        """Replay protection: each (boot, counter) is accepted once, counters only rise."""
        with self.lock, self.db:
            rows = self._rows("SELECT counter FROM boots WHERE boot=?", (boot,))
            if rows and counter <= rows[0][0]:
                return False
            if rows:
                self.db.execute("UPDATE boots SET counter=? WHERE boot=?", (counter, boot))
            else:
                self.db.execute("INSERT INTO boots VALUES(?,?)", (boot, counter))
            return True

    def sync(self, boot: str, body: dict, deliver: bool = True) -> str:
        """Store a validated board message and return the reply text."""
        with self.lock:
            with self.db:
                now = self.clock()
                self._expire()
                for ack in body["acks"]:
                    state = "applied" if ack["result"] == "ok" else "refused"
                    self.db.execute("UPDATE commands SET state=?, result=? WHERE id=? AND boot=? "
                                    "AND state IN ('sent','unconfirmed')", (state, ack["result"], ack["id"], boot))
                # a rebooted board has forgotten what it ran: never resend to it
                self.db.execute("UPDATE commands SET state='unconfirmed' WHERE state='sent' AND boot<>?", (boot,))
                self.last, self.last_t = body, now
                self.db.execute("INSERT OR IGNORE INTO kv VALUES('board_seen', '1')")
                if now - self.history_t >= HISTORY_EVERY_S:
                    self._record(now, body["status"])
                desired = self.desired()
                lines = ["v=1"]
                if deliver and body["remote"] and body["setpoints"] != desired:
                    lines.append("sp=" + ",".join(f"{k}:{v}" for k, v in desired.items()))
                queued = self._rows("SELECT id,target,action,number FROM commands WHERE state='queued' "
                                    "OR (state='sent' AND boot=?) ORDER BY id LIMIT 8", (boot,)) if deliver else []
                for cid, target, action, number in queued:
                    lines.append(f"cmd={cid},{target},{action},{number}")
                    self.db.execute("UPDATE commands SET state='sent', boot=? WHERE id=?", (boot, cid))
            self.update_alarms()
            return "\n".join(lines) + "\n"

    def _record(self, now: float, status: dict) -> None:
        self.history_t = now
        sensors, control = status["sensors"], status["control"]
        point = {**{k: sensors[k] for k in NUMERIC}, **{k: control[k] for k in FLAGS}}
        self.db.execute("INSERT INTO samples VALUES(?,?)", (now, json.dumps(point)))
        self.db.execute("DELETE FROM samples WHERE t<?", (now - self.retain_s,))
        self.db.execute("DELETE FROM boots WHERE rowid <= (SELECT MAX(rowid) FROM boots) - 10000")

    # ---- alarms ----
    def update_alarms(self) -> None:
        with self.lock, self.db:
            now = self.clock()
            offline = not self.online()
            active = {}
            if not offline:
                active = {a["code"]: a["level"] for a in self.last["status"]["alerts"]}
                sample = self.last["status"]["sample"]
                if sample["stale"] or sample["age_s"] > 15:  # connected, but the control loop stopped reading
                    active["STALE"] = "alarm"
            elif self.last is not None or now - self.started >= OFFLINE_AFTER_S:
                active["BOARD_OFFLINE"] = "alarm"
            newest = self._rows("SELECT data FROM mold WHERE id IN "
                                "(SELECT MAX(id) FROM mold GROUP BY json_extract(data, '$.bay'), "
                                "json_extract(data, '$.camera'))")
            if any(json.loads(d)["verdict"] == "SUSPECT" for d, in newest):
                active["MOLD_SUSPECT"] = "warn"
            open_codes = set()
            for row_id, code, level in self._rows("SELECT id, code, level FROM alarms WHERE cleared IS NULL"):
                # while offline the board's alarms are unknown, so they stay as they were
                unknown = offline and code not in ("BOARD_OFFLINE", "MOLD_SUSPECT")
                if unknown or active.get(code) == level:
                    open_codes.add(code)
                else:
                    self.db.execute("UPDATE alarms SET cleared=? WHERE id=?", (now, row_id))
            for code, level in active.items():
                if code not in open_codes:
                    self.db.execute("INSERT INTO alarms(code,level,raised) VALUES(?,?,?)", (code, level, now))

    def alarms(self, active: bool = True, limit: int = 100) -> list:
        self.update_alarms()
        where = "WHERE cleared IS NULL " if active else ""
        with self.lock:
            rows = self._rows(f"SELECT code,level,raised,cleared FROM alarms {where}ORDER BY id DESC LIMIT ?",
                              (limit,))
        return [{"code": c, "level": lv, "message": ALARM_TEXT.get(c, c), "raised_at": iso(r),
                 "cleared_at": iso(x) if x else None} for c, lv, r, x in rows]

    # ---- mold ----
    def add_mold(self, result: dict) -> dict:
        with self.lock, self.db:
            self.db.execute("INSERT INTO mold(t,data) VALUES(?,?)", (self.clock(), json.dumps(result)))
        self.update_alarms()
        return self.mold_results(1)[0]

    def mold_results(self, limit: int = 20) -> list:
        with self.lock:
            rows = self._rows("SELECT id,t,data FROM mold ORDER BY id DESC LIMIT ?", (limit,))
        return [{"id": i, "checked_at": iso(t), **json.loads(d), "validated": False} for i, t, d in rows]

    def bay_result(self, bay: int):
        with self.lock:
            rows = self._rows("SELECT id,t,data FROM mold WHERE json_extract(data, '$.bay')=? "
                              "ORDER BY id DESC LIMIT 1", (bay,))
        return {"id": rows[0][0], "checked_at": iso(rows[0][1]), "t": rows[0][1],
                **json.loads(rows[0][2]), "validated": False} if rows else None

    def camera_results(self, cameras: tuple) -> list:
        """Latest real result of each camera: verdict and time only, nothing else leaves the server."""
        out, now = [], self.clock()
        with self.lock:
            for camera in cameras:
                rows = self._rows("SELECT t,data FROM mold WHERE json_extract(data, '$.camera')=? "
                                  "AND json_extract(data, '$.simulated')=0 ORDER BY id DESC LIMIT 1", (camera,))
                t, data = rows[0] if rows else (None, None)
                out.append({"camera": camera, "verdict": json.loads(data)["verdict"] if rows else None,
                            "checked_at": iso(t) if rows else None,
                            "age_s": round(now - t, 1) if rows else None})
        return out

    def schedule(self, bay_count: int) -> dict:
        with self.lock:
            rows = self._rows("SELECT v FROM kv WHERE k='mold_schedule'")
        saved = json.loads(rows[0][0]) if rows else {"enabled": False, "interval_hours": 24,
                                                     "selected_bays": list(range(1, bay_count + 1))}
        return {**saved, "selected_bays": [b for b in saved["selected_bays"] if b <= bay_count]}

    def set_schedule(self, value: dict) -> None:
        with self.lock, self.db:
            self.db.execute("INSERT OR REPLACE INTO kv VALUES('mold_schedule', ?)", (json.dumps(value),))

    def board_seen(self) -> bool:
        with self.lock:
            return bool(self._rows("SELECT 1 FROM kv WHERE k='board_seen'"))

    # ---- history ----
    def history(self, start: float, end: float, step: int, limit: int):
        with self.lock:
            if step:
                rows = self._rows("SELECT t,data FROM samples WHERE t>=? AND t<=? ORDER BY t", (start, end))
            else:
                rows = self._rows("SELECT t,data FROM samples WHERE t>=? AND t<=? ORDER BY t DESC LIMIT ?",
                                  (start, end, limit + 1))[::-1]
        points = [(t, json.loads(d)) for t, d in rows]
        if step:
            points = self._downsample(points, step)
        return [{"t": iso(t), **d} for t, d in points[-limit:]], len(points) > limit

    @staticmethod
    def _downsample(points: list, step: int) -> list:
        buckets = {}
        for t, data in points:
            buckets.setdefault(int(t // step) * step, []).append(data)
        out = []
        for t, group in buckets.items():
            averages = {}
            for key in NUMERIC:
                values = [g[key] for g in group if g[key] is not None]
                averages[key] = round(sum(values) / len(values), 2) if values else None
            out.append((t, {**group[-1], **averages}))
        return out
