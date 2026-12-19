"""Run the mold checks the farmer scheduled and post one result per bay (camera laptop).

Give one command per bay. It takes one picture, judges it, and prints as its LAST line either
NORMAL, SUSPECT, CANNOT_JUDGE, or JSON such as {"verdict": "SUSPECT", "score": 0.7, "threshold": 0.55}.

  FYP_API_TOKEN=<camera key> python3 tools/camera_agent.py --url https://chamber.example \\
      --detector my-detector --check 1="python3 check.py --camera 0" --check 2="python3 check.py --camera 1"

The commands come only from this command line. Nothing received from the server is ever run.
"""
import argparse
import calendar
import json
import os
import shlex
import subprocess
import sys
import time
import urllib.error
import urllib.request

CHECK_TIMEOUT_S = 300
VERDICTS = ("NORMAL", "SUSPECT", "CANNOT_JUDGE")


def call(url: str, token: str, method: str, route: str, body: dict = None) -> dict:
    request = urllib.request.Request(f"{url.rstrip('/')}/api/v1/{route}", method=method,
                                     data=None if body is None else json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"})
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=10) as response:
        return json.loads(response.read())


def judge(command: str) -> dict:
    """Run one bay's check. Anything unexpected is CANNOT_JUDGE, never NORMAL."""
    try:
        done = subprocess.run(shlex.split(command), capture_output=True, text=True, timeout=CHECK_TIMEOUT_S)
        lines = done.stdout.strip().splitlines()
        if done.returncode != 0 or not lines:
            return {"verdict": "CANNOT_JUDGE", "note": f"check failed (exit {done.returncode})"}
        last = lines[-1].strip()
        found = {"verdict": last} if last in VERDICTS else json.loads(last)
        if found["verdict"] not in VERDICTS:
            raise ValueError("unknown verdict")
        return {k: found[k] for k in ("verdict", "score", "threshold", "note") if k in found}
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as error:
        return {"verdict": "CANNOT_JUDGE", "note": f"check failed: {type(error).__name__}"}


def seconds(stamp: str) -> int:
    return calendar.timegm(time.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ"))


def run_due(url: str, token: str, checks: dict, detector: str, simulated: bool) -> list:
    """Check every bay that is due now. Times are compared with the server's clock only."""
    schedule = call(url, token, "GET", "mold-schedule")
    done = []
    for bay in schedule["bays"]:
        # a demo result is made up: no camera has checked that bay yet
        never = (bay["last_result"] or {}).get("detector") == "demo"
        if not bay["next_check"] or (not never and seconds(bay["next_check"]) > seconds(schedule["server_time"])):
            continue
        number = bay["bay"]
        if number not in checks:
            print(f"bay {number} is due but has no --check command here", file=sys.stderr)
            continue
        result = {**judge(checks[number]), "detector": detector, "bay": number, "camera": f"bay{number}",
                  "simulated": simulated}
        call(url, token, "POST", "mold", result)
        print(f"bay {number}: {result['verdict']}", flush=True)
        done.append(number)
    return done


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", default="http://127.0.0.1:8770")
    parser.add_argument("--check", action="append", required=True, metavar="BAY=COMMAND")
    parser.add_argument("--detector", required=True)
    parser.add_argument("--simulated", action="store_true", help="mark results as not from real crop photos")
    parser.add_argument("--once", action="store_true", help="check what is due and exit")
    parser.add_argument("--poll", type=int, default=60, help="seconds between looks at the schedule")
    args = parser.parse_args(argv)
    token = os.environ.get("FYP_API_TOKEN")
    if not token:
        parser.error("set FYP_API_TOKEN to the camera key")
    checks = {}
    for item in args.check:
        bay, _, command = item.partition("=")
        if not bay.isdigit() or not command:
            parser.error(f"--check must look like 1=COMMAND, not {item!r}")
        checks[int(bay)] = command
    while True:
        try:
            run_due(args.url, token, checks, args.detector, args.simulated)
        except (urllib.error.URLError, OSError, ValueError) as error:
            print(f"server not reachable: {error}", file=sys.stderr)
            if args.once:
                return 1
        if args.once:
            return 0
        time.sleep(max(args.poll, 10))


if __name__ == "__main__":
    sys.exit(main())
