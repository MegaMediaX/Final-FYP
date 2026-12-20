# save_photos.py
# Run on the laptop. Sends 'c' to the camera controller every N seconds and saves the
# two JPEGs it streams back, one per camera.
#
# Usage:
#   pip install pyserial
#   python save_photos.py COM5 --out photos --interval 60
#   (use --once to take a single set and exit)
#
# Files are saved as photos/CAM1_<timestamp>.jpg and photos/CAM2_<timestamp>.jpg.

import argparse
import os
import time

import serial


def run(port, out_dir, interval, once):
    os.makedirs(out_dir, exist_ok=True)
    ser = serial.Serial(port, 115200, timeout=5)
    time.sleep(2)  # let the board finish its reset after the port opens

    next_shot = time.time()
    while True:
        if time.time() >= next_shot:
            ser.write(b"c")
            next_shot = time.time() + interval
            print("Requested a photo set.")

        line = ser.readline()
        if not line:
            continue

        if line.startswith(b"IMG "):
            parts = line.decode(errors="replace").split()
            cam, length = parts[1], int(parts[2])
            data = ser.read(length)
            if len(data) != length:
                print(f"{cam}: got {len(data)} of {length} bytes, skipped")
                continue
            stamp = time.strftime("%Y%m%d_%H%M%S")
            path = os.path.join(out_dir, f"{cam}_{stamp}.jpg")
            with open(path, "wb") as f:
                f.write(data)
            print(f"Saved {path} ({length} bytes)")
        else:
            print(line.decode(errors="replace").rstrip())

        if once and line.startswith(b"CAPTURE END"):
            break


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("port", help="serial port, e.g. COM5")
    p.add_argument("--out", default="photos")
    p.add_argument("--interval", type=int, default=60, help="seconds between photo sets")
    p.add_argument("--once", action="store_true")
    a = p.parse_args()
    run(a.port, a.out, a.interval, a.once)
