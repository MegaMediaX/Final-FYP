"""Send the laptop detector's latest result for each camera to the Chamber app.

It only reads the detector's local pages (CAM1 :8766, CAM2 :8767), so the detector needs no change and
keeps working with no network. Sends the verdict and the camera name, never a photo or a score.

    python3 send_mold.py                 (leave running; Ctrl+C stops)
The camera key is read from ~/.config/fyp-demo/camera_key (mode 0600).
"""
import argparse
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

URL = "https://oradion.tech/chamber"
KEY_FILE = Path.home() / ".config" / "fyp-demo" / "camera_key"
PORTS = {"CAM1": 8766, "CAM2": 8767}
MAX_AGE_S = 120  # an older result is not sent: the card must turn grey when the check stops


def verdict(state: dict):
    """NORMAL, SUSPECT, or None when there is nothing current. Only a watched photo folder counts
    (chamber-run): the detector names those photos "..._folder.jpg", so replay and webcam runs are not sent."""
    if state.get("error") or not state.get("seq") or not str(state.get("note", "")).endswith("_folder.jpg"):
        return None
    if state.get("age", MAX_AGE_S + 1) > MAX_AGE_S:
        return None
    return "SUSPECT" if state.get("alarm") else "NORMAL"


def read_state(port: int):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(f"http://127.0.0.1:{port}/state.json", timeout=3) as response:
            return json.load(response)
    except (OSError, ValueError):
        return None


def send(url: str, key: str, camera: str, result: str) -> None:
    body = {"verdict": result, "detector": "laptop-anomaly", "camera": camera}
    request = urllib.request.Request(url.rstrip("/") + "/api/v1/mold", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
    with urllib.request.urlopen(request, timeout=10):
        pass


def step(url: str, key: str, sent: dict, reader=read_state) -> None:
    for camera, port in PORTS.items():
        state = reader(port)
        result = verdict(state) if state else None
        if result is None or sent.get(camera) == state["note"]:  # one message per new photo
            continue
        try:
            send(url, key, camera, result)
        except (urllib.error.URLError, OSError) as error:  # offline: the next photo tries again
            print(f"{camera}: not sent ({error})", flush=True)
            continue
        sent[camera] = state["note"]
        print(f"{time.strftime('%H:%M:%S')} {camera}: {'looks different' if result == 'SUSPECT' else 'looks normal'}",
              flush=True)


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", default=URL)
    parser.add_argument("--key-file", default=str(KEY_FILE))
    args = parser.parse_args(argv)
    key = Path(args.key_file).read_text().strip()
    print(f"sending camera results to {args.url} (Ctrl+C stops)", flush=True)
    sent = {}
    try:
        while True:
            step(args.url, key, sent)
            time.sleep(5)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
