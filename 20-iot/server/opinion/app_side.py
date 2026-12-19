"""Second opinion for the hosted app: key from the server's environment only, "off" when it is not set.

    opinion = AppSecondOpinion()          # once, at server start
    opinion.check(photo_bytes) -> {"status": "off"} | {"status": "done", "verdict", "reason", "model", "cost"}
                                  | {"status": "error", "message"}

It blocks for the length of the API call: run it off the request thread if that matters.
Every call costs money, so only an authenticated sender (a device key or a signed-in person) may reach it."""
import base64
import io
import json
import os
import pathlib
import sys
import threading
import time

HERE = pathlib.Path(__file__).resolve().parent
for folder in (HERE, HERE.parent / "09-demo-tuesday"):  # the bundle keeps second_opinion.py beside this file
    if (folder / "second_opinion.py").is_file():
        sys.path.insert(0, str(folder))
        break
import second_opinion as O  # noqa: E402

DAILY_CAP = 20
MAX_BYTES = 8_000_000


def load_refs(folder):
    blocks = []
    for i, ref in enumerate(json.loads((folder / "labels.json").read_text(encoding="utf-8")), 1):
        data = base64.standard_b64encode((folder / ref["file"]).read_bytes()).decode("ascii")
        blocks += [{"type": "text", "text": f"Reference photo {i}: {ref['label']}"}, O.image_block(data)]
    blocks[-1] = {**blocks[-1], "cache_control": {"type": "ephemeral"}}
    return blocks


class AppSecondOpinion:
    def __init__(self, env=None, refs=HERE / "refs", client_factory=O.make_client, daily_cap=DAILY_CAP,
                 clock=time.time):
        key = ((os.environ if env is None else env).get(O.KEY_ENV) or "").strip()
        self.enabled = bool(key)
        self.daily_cap, self.clock = daily_cap, clock
        self.lock, self.day, self.used = threading.Lock(), None, 0
        self.client = client_factory(key) if key else None
        self.refs = load_refs(pathlib.Path(refs)) if key else []

    def status(self):
        return "idle" if self.enabled else "off"

    def _take_one(self):
        with self.lock:  # counted in memory: a server restart starts the day again
            today = int(self.clock() // 86400)
            if today != self.day:
                self.day, self.used = today, 0
            if self.used >= self.daily_cap:
                return False
            self.used += 1
            return True

    def check(self, photo):
        if not self.enabled:
            return {"status": "off"}
        if len(photo) > MAX_BYTES:
            return {"status": "error", "message": "the photo is too large"}
        try:
            sent = O.jpeg_b64(io.BytesIO(photo), O.PHOTO_SIDE)
        except Exception:
            return {"status": "error", "message": "could not read the photo"}
        if not self._take_one():
            return {"status": "error", "message": f"daily limit of {self.daily_cap} checks reached"}
        try:
            return {"status": "done", **O.ask(self.client, self.refs, sent)}
        except Exception as e:
            return {"status": "error", "message": O.plain_error(e)}
