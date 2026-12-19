# save_photos.py  (version 3, 18 Dec 2026: with --analyse, the pair status is sent back to the
# camera board as "MSTATUS <status>" so it reaches the Blynk phone dashboard)
# Runs on the laptop, connected to the camera board's USB port.
# The camera board takes the photos on its own schedule (DS3231 clock); this script listens,
# saves each pair, and (with --analyse) judges mushroom status from colour with mushroom_status.py.
#
# Usage (Thonny: %Run save_photos.py COM5 ...):
#   python save_photos.py COM5 --analyse                 listen and save every scheduled pair
#   python save_photos.py COM5 --interval 30 --analyse   also set the board's interval to 30 min (kept in its flash)
#   python save_photos.py COM5 --now --once              take one pair now and stop
#   python save_photos.py COM5 --cam 1 --once            Camera 1 only, one photo (one-camera test)
#   python save_photos.py COM5 --set-time                set the DS3231 to the laptop's clock
#
# Files: photos/<YYYY-MM-DD>/CAM1_<stamp>.jpg and CAM2_<stamp>.jpg, stamp from the DS3231.
# Note: opening the port resets the camera board. The interval and schedule survive the reset.

import argparse
import os
import time

import serial

# Turn a camera's photo the right way up before saving (degrees, counter-clockwise).
# Set once the cameras are fixed on the box walls (e.g. "CAM2": 180 if it is mounted upside down).
ROTATE = {"CAM1": 0, "CAM2": 180}   # CAM2 turned 180 deg (team request, 17 Dec)


def fix_rotation(path, cam):
    deg = ROTATE.get(cam, 0)
    if not deg:
        return
    try:
        from PIL import Image
    except ImportError:
        print("note: Pillow not installed, photo saved without rotation")
        return
    with Image.open(path) as im:
        im.rotate(deg, expand=True).save(path, quality=95)


def send(ser, cmd):
    ser.write((cmd + "\n").encode())


def run(a):
    ser = serial.Serial(a.port, 115200, timeout=5)
    time.sleep(3)                      # board resets when the port opens; let it boot
    if a.set_time:
        send(ser, "TIME " + time.strftime("%Y-%m-%d %H:%M:%S"))
    if a.interval:
        send(ser, f"INT {a.interval}")
    if a.now or a.cam:
        send(ser, {None: "CAP", 1: "CAP1", 2: "CAP2"}[a.cam])
    send(ser, "STATUS")

    analyse = None
    if a.analyse:
        import mushroom_status
        cfg = mushroom_status.load_cfg()

        def analyse(paths, d):
            pair_status, results = mushroom_status.analyse_pair(paths, cfg, d)
            mushroom_status.print_result(pair_status, results)
            send(ser, f"MSTATUS {pair_status}")   # camera board passes it on to Blynk

    pair, pair_dir = {}, None
    print("Listening. Stop with Ctrl+C (or Thonny's Stop button).")
    while True:
        line = ser.readline()
        if not line:
            continue
        if line.startswith(b"IMG "):
            parts = line.decode(errors="replace").split()
            cam, length = parts[1], int(parts[2])
            stamp = parts[3] if len(parts) > 3 else time.strftime("%Y%m%d_%H%M%S")
            data = ser.read(length)
            if len(data) != length:
                print(f"{cam}: got {len(data)} of {length} bytes, skipped")
                continue
            day = f"{stamp[0:4]}-{stamp[4:6]}-{stamp[6:8]}" if stamp[:8].isdigit() else "no_rtc"
            pair_dir = os.path.join(a.out, day)
            os.makedirs(pair_dir, exist_ok=True)
            path = os.path.join(pair_dir, f"{cam}_{stamp}.jpg")
            with open(path, "wb") as f:
                f.write(data)
            fix_rotation(path, cam)
            pair[cam] = path
            print(f"Saved {path} ({length} bytes)")
            continue

        text = line.decode(errors="replace").rstrip()
        if text:
            print(text)
        if text.startswith("CAPTURE START"):
            pair = {}
        elif text.startswith("CAPTURE END"):
            if analyse and pair:
                analyse(pair, pair_dir)
            if a.once:
                break
    ser.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("port", help="serial port of the camera board, e.g. COM5")
    p.add_argument("--out", default="photos")
    p.add_argument("--interval", type=int, help="set the board's photo interval in minutes (1-1440)")
    p.add_argument("--now", action="store_true", help="take a pair now")
    p.add_argument("--cam", type=int, choices=[1, 2], help="take one photo now from this camera only")
    p.add_argument("--once", action="store_true", help="stop after the first set")
    p.add_argument("--set-time", action="store_true", help="set the DS3231 to the laptop clock")
    p.add_argument("--analyse", action="store_true", help="judge mushroom status after each pair")
    run(p.parse_args())
