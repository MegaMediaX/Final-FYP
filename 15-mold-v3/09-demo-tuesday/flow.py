"""The "Check now" flow: one photo, step by step, for the page at /flow.
Steps that do not really run in this demo are marked "planned" and say so. No mail is ever sent."""
import pathlib
import threading
import time

import second_opinion as O

PACE = 0.9  # seconds a finished step stays alone, so an audience can follow

STEPS = [("photo", "Camera photo"), ("model", "Detector on the Nitro"), ("vps", "Send to the VPS"),
         ("opus", "Claude Opus second opinion"), ("email", "Email to the farmer")]


class Flow:
    """`latest()` gives (path, source text, time) of the newest photo or None; `score(path)` runs the detector."""

    def __init__(self, latest, score, opinion, outbox, pace=PACE):
        self.latest, self.score, self.opinion = latest, score, opinion
        self.outbox, self.pace = pathlib.Path(outbox), pace
        self.lock = threading.Lock()
        self.jpeg, self.thread = b"", None
        self.data = self._blank(0)

    def _blank(self, run):
        return dict(run=run, running=False, colour="grey", headline="Press Check now", email="",
                    steps=[dict(key=k, title=t, status="waiting", detail="") for k, t in STEPS])

    def snapshot(self):
        with self.lock:
            return {**self.data, "steps": [dict(s) for s in self.data["steps"]]}

    def start(self):
        with self.lock:
            if self.data["running"]:
                return False
            self.jpeg = b""
            self.data = {**self._blank(self.data["run"] + 1), "running": True, "headline": "Checking\u2026"}
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()
        return True

    def _step(self, key, status, detail):
        with self.lock:
            self.data["steps"] = [{**s, "status": status, "detail": detail} if s["key"] == key else s
                                  for s in self.data["steps"]]
        if status != "running":
            time.sleep(self.pace)

    def _show(self, **fields):
        with self.lock:
            self.data = {**self.data, **fields}

    def _run(self):
        try:
            self._check()
        except Exception as e:  # the page must say it failed, never stay on "checking"
            print("check failed:", type(e).__name__, e)
            self._show(colour="grey", headline="The check failed. See the terminal.")
        finally:
            self._show(running=False)

    def _check(self):
        self._step("photo", "running", "Waiting for a photo\u2026")
        newest = self.latest()
        if newest is None:
            self._step("photo", "failed", "No photo has arrived yet.")
            self._show(headline="No photo to check")
            return
        path, source, taken = newest
        self._step("photo", "done", f"Got it from {source}, {max(0, time.time() - taken):.0f} s ago. "
                                    "The ESP32-CAM is not connected yet (planned).")
        self._step("model", "running", "The model is looking at the photo\u2026")
        r, self.jpeg = self.score(path)
        flagged = r["score"] > r["threshold"]
        self._step("model", "done", f"Score {r['score']:.2f}, threshold {r['threshold']:.2f}: "
                                    + ("looks different from the healthy photos." if flagged
                                       else "looks like the healthy photos."))
        self._step("vps", "planned", "Planned: the VPS is not connected to this demo. Everything runs from the Nitro.")
        if not flagged:
            self._step("opus", "skipped", "Not asked: nothing was flagged.")
            self._step("email", "skipped", "No email: nothing was flagged.")
            self._show(**O.decide(False, None))
            return
        self._show(colour="red", headline="NOT HEALTHY: asking for a second opinion\u2026")
        answer = self._ask(path)
        if answer["status"] == "done":
            self._step("opus", "done", f"{O.LABELS[answer['verdict']]}: {answer['reason']}")
        elif answer["status"] == "off":
            self._step("opus", "skipped", "Second opinion off: no API key. No photo left this laptop.")
        else:
            self._step("opus", "failed", f"No answer: {answer.get('message', 'unknown problem')}")
        decision = O.decide(True, answer)
        if decision["send_email"]:
            mail = O.farmer_email(answer["reason"])
            self.outbox.mkdir(parents=True, exist_ok=True)
            (self.outbox / "farmer-email.eml").write_bytes(bytes(mail))
            self._show(email=f"Subject: {mail['Subject']}\n\n{mail.get_content()}")
            self._step("email", "planned", "Written but NOT sent: no mail method or address has been chosen.")
        elif answer["status"] == "done":
            self._step("email", "skipped", "No email: a person checks first.")
        else:
            self._step("email", "skipped", "No email: it is only written when Opus also sees mold.")
        self._show(**decision)

    def _ask(self, path):
        if not (self.opinion and self.opinion.enabled):
            return dict(status="off")
        if not self.opinion.request(path, "check now"):
            if self.opinion.thread:  # an alarm check is in progress: wait, then ask about this photo
                self.opinion.thread.join()
            if not self.opinion.request(path, "check now"):
                return self.opinion.snapshot()
        self._step("opus", "running", "Sent to Anthropic. Opus is looking\u2026")
        if self.opinion.thread:
            self.opinion.thread.join()
        return self.opinion.snapshot()
