"""The "Check now" flow: one camera check at a time, asked for in the app and answered by the camera computer.

The camera computer polls, so it needs no open port. Photos are held in memory only long enough to ask for the
second opinion; they are never stored or served. See ../CHECK-NOW.md."""
import base64
import binascii
import os
import smtplib
import sys
import threading
from email.message import EmailMessage
from pathlib import Path

import validate

WAIT_CAMERA_S, WORK_S, ASK_S = 30, 120, 150
CAMERA_ONLINE_S = 10
EMAILS_PER_DAY = 5
MAX_UPLOAD = 4 * 1024 * 1024
SOURCES = ("esp32", "webcam", "network", "folder", "simulated")
VERDICTS = ("NORMAL", "SUSPECT", "CANNOT_JUDGE")


class NoOpinion:
    enabled = False

    def check(self, photo):
        return {"status": "off"}


def load_opinion():
    """The vendored second-opinion module; "off" without a key or without its libraries."""
    if not os.environ.get("ANTHROPIC_API_KEY", "").strip():
        return NoOpinion()
    try:
        sys.path.append(str(Path(__file__).resolve().parent / "opinion"))
        from app_side import AppSecondOpinion
        return AppSecondOpinion()
    except Exception as error:  # the app must run without it
        print(f"second opinion off: {type(error).__name__}", file=sys.stderr)
        return NoOpinion()


class Mailer:
    """Alert e-mail over SMTP. Off unless host, sender and recipient are all set."""

    def __init__(self, env=None):
        env = os.environ if env is None else env
        get = lambda name: (env.get(name) or "").strip()
        self.host, self.sender, self.to = get("FYP_SMTP_HOST"), get("FYP_SMTP_FROM"), get("FYP_ALERT_TO")
        self.port, self.user, self.password = int(get("FYP_SMTP_PORT") or 587), get("FYP_SMTP_USER"), get("FYP_SMTP_PASSWORD")
        self.enabled = bool(self.host and self.sender and self.to)

    def send(self, subject: str, text: str) -> None:
        message = EmailMessage()
        message["Subject"], message["From"], message["To"] = subject, self.sender, self.to
        message.set_content(text)
        with smtplib.SMTP(self.host, self.port, timeout=20) as smtp:
            smtp.starttls()
            if self.user:
                smtp.login(self.user, self.password)
            smtp.send_message(message)


class CheckFlow:
    def __init__(self, clock, opinion=None, mailer=None, background=True):
        self.clock, self.background = clock, background
        self.opinion = opinion or NoOpinion()
        self.mailer = mailer or Mailer({})
        self.lock = threading.RLock()
        self.job, self.count, self.camera_seen = None, 0, None
        self.mail_day, self.mails = None, 0

    # ---- what the app sees ----
    def view(self) -> dict:
        with self.lock:
            self._expire()
            job = {k: v for k, v in self.job.items() if k != "since"} if self.job else None
            seen = self.camera_seen
            return {"job": job, "camera_online": seen is not None and self.clock() - seen < CAMERA_ONLINE_S,
                    "second_opinion_ready": self.opinion.enabled, "email_ready": self.mailer.enabled}

    def start(self) -> dict:
        with self.lock:
            self._expire()
            if not self.job or self.job["phase"] == "done":
                self.count += 1
                self.job = dict(id=self.count, phase="waiting_camera", since=self.clock(), source=None,
                                simulated=False, local=None, opinion=None, outcome=None, email=None)
            return self.view()

    def _move(self, phase: str, **changes) -> None:
        self.job = {**self.job, **changes, "phase": phase, "since": self.clock()}

    def _expire(self) -> None:
        job = self.job
        if not job or job["phase"] == "done":
            return
        limit = {"waiting_camera": WAIT_CAMERA_S, "asking": ASK_S}.get(job["phase"], WORK_S)
        if self.clock() - job["since"] > limit:
            if job["phase"] == "asking":
                self._move("done", opinion={"status": "error"}, outcome="check")
            else:
                self._move("done", outcome="no_camera" if job["phase"] == "waiting_camera" else "timeout")

    # ---- what the camera computer sends ----
    def next_job(self) -> dict:
        with self.lock:
            self._expire()
            self.camera_seen = self.clock()
            if self.job and self.job["phase"] == "waiting_camera":
                self._move("capturing")
                return {"id": self.job["id"]}
            return {"id": None}

    def _current(self, body, *phases) -> None:
        self._expire()
        validate.require(self.job is not None and body.get("id") == self.job["id"] and self.job["phase"] in phases,
                         "this check is over or not at that step", "id")

    def step(self, body) -> dict:
        validate.require(set(body) == {"id", "step", "source"}, "send id, step and source", "body")
        validate.require(body["step"] == "scoring", "step must be scoring", "step")
        validate.require(body["source"] in SOURCES, "unknown source", "source")
        with self.lock:
            self.camera_seen = self.clock()
            self._current(body, "capturing")
            self._move("scoring", source=body["source"], simulated=body["source"] == "simulated")
            return {"ok": True}

    def result(self, body) -> dict:
        validate.require({"id", "verdict"} <= set(body) <= {"id", "verdict", "photo"},
                         "send id, verdict and optionally photo", "body")
        validate.require(body["verdict"] in VERDICTS, "verdict must be NORMAL, SUSPECT or CANNOT_JUDGE", "verdict")
        photo = None
        if body.get("photo") is not None:
            try:
                photo = base64.b64decode(body["photo"], validate=True)
            except (binascii.Error, ValueError, TypeError):
                raise validate.Invalid("photo must be base64", "photo") from None
        with self.lock:
            self.camera_seen = self.clock()
            self._current(body, "scoring")
            if body["verdict"] != "SUSPECT":
                outcome = "healthy" if body["verdict"] == "NORMAL" else "cannot_judge"
                self._move("done", local=body["verdict"], outcome=outcome)
                return {"ok": True}
            # A simulated check never spends money or sends mail.
            if self.job["simulated"] or not photo or not self.opinion.enabled:
                self._move("done", local="SUSPECT", opinion={"status": "off"}, outcome="check")
                return {"ok": True}
            self._move("asking", local="SUSPECT")
            job_id = self.job["id"]
        if self.background:
            threading.Thread(target=self._ask, args=(job_id, photo), daemon=True).start()
        else:
            self._ask(job_id, photo)
        return {"ok": True}

    def _ask(self, job_id: int, photo: bytes) -> None:
        try:
            answer = self.opinion.check(photo)
        except Exception:
            answer = {"status": "error"}
        opinion = {k: answer.get(k) for k in ("status", "verdict", "reason")}
        mold = opinion["status"] == "done" and opinion["verdict"] == "mold"
        email = self._alert(opinion) if mold else None
        with self.lock:
            if self.job and self.job["id"] == job_id and self.job["phase"] == "asking":
                self._move("done", opinion=opinion, outcome="mold" if mold else "check", email=email)

    def _alert(self, opinion: dict) -> str:
        if not self.mailer.enabled:
            return "off"
        with self.lock:
            day = int(self.clock() // 86400)
            if day != self.mail_day:
                self.mail_day, self.mails = day, 0
            if self.mails >= EMAILS_PER_DAY:
                return "limit"
            self.mails += 1
        try:
            self.mailer.send("Mushroom chamber: possible mold, please check now",
                             "The camera check flagged a photo and the second opinion says it may be mold.\n"
                             f"Reason given: {opinion.get('reason') or 'none'}\n\n"
                             "This is not a diagnosis. Please look at the bay and get support if needed.\n")
            return "sent"
        except Exception as error:
            print(f"alert e-mail failed: {type(error).__name__}", file=sys.stderr)
            return "failed"
