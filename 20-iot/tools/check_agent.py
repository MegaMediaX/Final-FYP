"""Answer the app's "Check now" button (runs on the camera laptop). See ../CHECK-NOW.md.

  FYP_CAMERA_KEY=<camera key> python3 tools/check_agent.py --url https://oradion.tech/chamber --webcam 0
  ... --url https://oradion.tech/chamber --url-camera http://<camera-on-this-network>/capture
  ... --url http://127.0.0.1:8770 --example suspect        (no camera, no model; marked simulated)

It uses the demo's camera sources and healthy-photo bank (15-mold-v3/09-demo-tuesday) without changing them."""
import argparse
import base64
import io
import os
import pathlib
import sys
import time
import urllib.error

from camera_agent import call

DEMO = pathlib.Path(__file__).resolve().parents[2] / "15-mold-v3" / "09-demo-tuesday"
FRAMES, NEEDED = 3, 2


def small_jpeg_b64(path) -> str:
    """Upright, at most 1568 px and without EXIF, so no location or camera data leaves the laptop."""
    from PIL import Image, ImageOps
    with Image.open(path) as image:
        copy = ImageOps.exif_transpose(image).convert("RGB")
    copy.thumbnail((1568, 1568))
    out = io.BytesIO()
    copy.save(out, "JPEG", quality=90)
    return base64.b64encode(out.getvalue()).decode("ascii")


def camera_judge(args):
    """Returns (source name, function giving (verdict, photo path or None))."""
    sys.path.insert(0, str(DEMO))
    import build_bank
    import demo_lib
    import sources
    args.url, args.folder, args.prefix, args.include_existing = args.url_camera, None, "", False
    source = sources.make_source(args, demo_lib.DATA / "live")
    device = demo_lib.device()
    detector = build_bank.load(args.bank or str(demo_lib.DATA / "bank.pt"), demo_lib.B.Extractor(device), device)
    name = "webcam" if args.webcam is not None else "network"

    def judge():
        above, worst = 0, None
        for _ in range(FRAMES):
            path = source.grab()
            if path is None:
                return "CANNOT_JUDGE", None
            score = detector.score(path)["score"]
            above += score > detector.threshold
            if worst is None or score > worst[0]:
                worst = (score, path)
        return ("SUSPECT", worst[1]) if above >= NEEDED else ("NORMAL", None)
    return name, judge


def answer(server: str, key: str, job: int, source: str, judge) -> str:
    call(server, key, "POST", "check/step", {"id": job, "step": "scoring", "source": source})
    try:
        verdict, path = judge()
        photo = small_jpeg_b64(path) if path else None
    except Exception as error:  # never report healthy when something broke
        print(f"check failed: {type(error).__name__}: {error}", file=sys.stderr)
        verdict, photo = "CANNOT_JUDGE", None
    body = {"id": job, "verdict": verdict, **({"photo": photo} if photo else {})}
    call(server, key, "POST", "check/result", body)
    return verdict


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", default="http://127.0.0.1:8770", help="the chamber app")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--webcam", type=int, metavar="N")
    source.add_argument("--url-camera", help="snapshot URL of a camera on the local network")
    source.add_argument("--example", choices=["healthy", "suspect"], help="no camera: a simulated answer")
    parser.add_argument("--bank", help="healthy-photo bank from build_bank.py")
    parser.add_argument("--v4l2-controls")
    args = parser.parse_args(argv)
    key = os.environ.get("FYP_CAMERA_KEY")
    if not key:
        parser.error("set FYP_CAMERA_KEY to the camera key")
    server = args.url
    if args.example:
        verdict = "NORMAL" if args.example == "healthy" else "SUSPECT"
        name, judge = "simulated", lambda: (verdict, None)
    else:
        name, judge = camera_judge(args)
    print("waiting for Check now (Ctrl-C to stop)", flush=True)
    while True:
        try:
            job = call(server, key, "GET", "check/next")["id"]
            if job is not None:
                print(f"check {job}: {answer(server, key, job, name, judge)}", flush=True)
        except (urllib.error.URLError, OSError, ValueError) as error:
            print(f"server: {error}", file=sys.stderr)
            time.sleep(5)
        time.sleep(2)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        pass
