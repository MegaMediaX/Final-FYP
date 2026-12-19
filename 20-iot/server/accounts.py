"""People, sessions and device keys for the hosted (public) mode. Standard library only.

Passwords are stored as scrypt hashes; session and camera tokens as SHA-256. A board key has to be
stored as it is, because the server needs it to check the board's HMAC signature.
"""
import hashlib
import hmac
import re
import secrets
import sqlite3
import threading
import time

SESSION_S = 12 * 3600
MIN_PASSWORD = 12
MAX_PASSWORD = 128
KINDS = ("board", "camera")
NAME = re.compile(r"[A-Za-z0-9_.-]{1,32}")
SCHEMA = """
CREATE TABLE IF NOT EXISTS users(name TEXT PRIMARY KEY, salt BLOB, hash BLOB);
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, name TEXT, expires REAL);
CREATE TABLE IF NOT EXISTS devices(id TEXT PRIMARY KEY, kind TEXT, key TEXT, revoked INTEGER DEFAULT 0);
"""


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()


def _scrypt(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode("utf-8", "replace"), salt=salt, n=2 ** 14, r=8, p=1, dklen=32)


class Accounts:
    def __init__(self, path: str, clock=time.time):
        self.clock = clock
        self.lock = threading.Lock()
        self.hashing = threading.Semaphore(2)  # each scrypt call takes 16 MB
        self.db = sqlite3.connect(path, check_same_thread=False, timeout=10)
        self.db.executescript(SCHEMA)

    def close(self) -> None:
        self.db.close()

    def _run(self, sql: str, args: tuple = ()) -> list:
        with self.lock, self.db:
            return self.db.execute(sql, args).fetchall()

    # ---- people ----
    def set_user(self, name: str, password: str) -> None:
        if not NAME.fullmatch(name):
            raise ValueError("name: 1-32 letters, digits, . _ -")
        if not MIN_PASSWORD <= len(password) <= MAX_PASSWORD:
            raise ValueError(f"password: {MIN_PASSWORD} to {MAX_PASSWORD} characters")
        salt = secrets.token_bytes(16)
        self._run("INSERT OR REPLACE INTO users VALUES(?,?,?)", (name, salt, _scrypt(password, salt)))
        self._run("DELETE FROM sessions WHERE name=?", (name,))

    def delete_user(self, name: str) -> bool:
        self._run("DELETE FROM sessions WHERE name=?", (name,))
        return bool(self._run("DELETE FROM users WHERE name=? RETURNING name", (name,)))

    def users(self) -> list:
        return [row[0] for row in self._run("SELECT name FROM users ORDER BY name")]

    def login(self, name: str, password: str):
        """A new session token, or None. Takes as long for an unknown name as for a wrong password."""
        rows = self._run("SELECT salt, hash FROM users WHERE name=?", (name,))
        salt, stored = rows[0] if rows else (b"\0" * 16, b"")
        with self.hashing:
            good = hmac.compare_digest(_scrypt(password[:MAX_PASSWORD], salt), stored)
        if not good:
            return None
        token = secrets.token_urlsafe(32)
        self._run("DELETE FROM sessions WHERE expires<?", (self.clock(),))
        self._run("INSERT INTO sessions VALUES(?,?,?)", (_digest(token), name, self.clock() + SESSION_S))
        return token

    def session_user(self, token: str):
        rows = self._run("SELECT name FROM sessions WHERE token=? AND expires>?", (_digest(token), self.clock()))
        return rows[0][0] if rows else None

    def logout(self, token: str) -> None:
        self._run("DELETE FROM sessions WHERE token=?", (_digest(token),))

    # ---- devices ----
    def add_device(self, device_id: str, kind: str) -> str:
        """Create a device and return its key (shown once). There is one chamber, so one active board."""
        if not NAME.fullmatch(device_id) or kind not in KINDS:
            raise ValueError("id: 1-32 letters, digits, . _ -; kind: board or camera")
        if self._run("SELECT 1 FROM devices WHERE id=?", (device_id,)):
            raise ValueError("this id was already used; pick a new one")
        if kind == "board" and self._run("SELECT 1 FROM devices WHERE kind='board' AND revoked=0"):
            raise ValueError("revoke the current board first")
        key = secrets.token_hex(32)
        stored = key if kind == "board" else _digest(key)
        self._run("INSERT INTO devices(id, kind, key) VALUES(?,?,?)", (device_id, kind, stored))
        return key

    def revoke_device(self, device_id: str) -> bool:
        return bool(self._run("UPDATE devices SET revoked=1, key='' WHERE id=? AND revoked=0 RETURNING id",
                              (device_id,)))

    def devices(self) -> list:
        rows = self._run("SELECT id, kind, revoked FROM devices ORDER BY id")
        return [{"id": i, "kind": k, "revoked": bool(r)} for i, k, r in rows]

    def board_key(self, device_id: str):
        rows = self._run("SELECT key FROM devices WHERE id=? AND kind='board' AND revoked=0", (device_id,))
        return rows[0][0] if rows else None

    def is_camera(self, token: str) -> bool:
        return bool(self._run("SELECT 1 FROM devices WHERE key=? AND kind='camera' AND revoked=0",
                              (_digest(token),)))
