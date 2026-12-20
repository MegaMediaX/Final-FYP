"""Answer the app's "Check now" from the two detector pages that are already running (CAM1 :8766, CAM2 :8767).

  python3 tools/check_from_pages.py --url https://oradion.tech/chamber

Use this instead of check_agent.py when the photos come from the camera board (chamber-run), not a webcam.
It sends only the verdict, never a photo. The camera key is read from ~/.config/fyp-demo/camera_key.
Verdict: SUSPECT if either camera is in alarm; NORMAL if both have a fresh result and neither is in alarm;
otherwise CANNOT_JUDGE (a stopped detector must never look healthy)."""
import argparse
import json
import pathlib
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from camera_agent import call  # noqa: E402

KEY_FILE = pathlib.Path.home() / ".config" / "fyp-demo" / "camera_key"
PORTS = {"CAM1": 8766, "CAM2": 8767}
MAX_AGE_S = 150  # photos arrive about once a minute


def read_state(port: int):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(f"http://127.0.0.1:{port}/state.json", timeout=3) as response:
            return json.load(response)
    except (OSError, ValueError):
        return None


def fresh(state) -> bool:
    return bool(state) and not state.get("error") and bool(state.get("seq")) \
        and str(state.get("note", "")).endswith("_folder.jpg") and state.get("age", MAX_AGE_S + 1) <= MAX_AGE_S


def judge(reader=read_state) -> str:
    states = [reader(port) for port in PORTS.values()]
    if any(fresh(s) and s.get("alarm") for s in states):
        return "SUSPECT"
    return "NORMAL" if all(fresh(s) for s in states) else "CANNOT_JUDGE"


def answer(server: str, key: str, job: int, reader=read_state) -> str:
    call(server, key, "POST", "check/step", {"id": job, "step": "scoring", "source": "folder"})
    verdict = judge(reader)
    call(server, key, "POST", "check/result", {"id": job, "verdict": verdict})
    return verdict


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", default="https://oradion.tech/chamber")
    args = parser.parse_args(argv)
    try:
        key = KEY_FILE.read_text().strip()
    except OSError:
        parser.error(f"no camera key in {KEY_FILE}")
    print("waiting for Check now (Ctrl-C to stop)", flush=True)
    while True:
        try:
            job = call(args.url, key, "GET", "check/next")["id"]
            if job is not None:
                print(f"{time.strftime('%H:%M:%S')} check {job}: {answer(args.url, key, job)}", flush=True)
        except (urllib.error.URLError, OSError, ValueError) as error:
            print(f"server: {error}", file=sys.stderr, flush=True)
            time.sleep(5)
        time.sleep(2)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        pass
