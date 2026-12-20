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
import re
import sys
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


MAX_JPEG = 200000          # same limit as the camera board
IDLE_S = 3.0               # give up on a photo only after this long with no new bytes


def read_exact(ser, length, idle_s=IDLE_S):
    """Read length bytes. No total time limit: only a silent link ends the read early."""
    data = bytearray()
    last = time.monotonic()
    while len(data) < length:
        chunk = ser.read(min(length - len(data), ser.in_waiting or 1))
        if chunk:
            data += chunk
            last = time.monotonic()
        elif time.monotonic() - last >= idle_s:
            break
    return bytes(data)


def read_line(ser, pending):
    """One line (b"" if none yet). A line split across two read timeouts is joined."""
    part = ser.readline()
    pending += part
    if not pending or (part and not pending.endswith(b"\n") and len(pending) < 4096):
        return b""
    line = bytes(pending)
    pending.clear()
    return line


def parse_header(line):
    """(cam, length, stamp) from an IMG line, or None if it is garbled."""
    parts = line.decode("ascii", errors="replace").split()
    if len(parts) < 3 or parts[1] not in ("CAM1", "CAM2") or not parts[2].isdigit():
        return None
    length = int(parts[2])
    if not 0 < length <= MAX_JPEG:
        return None
    stamp = parts[3] if len(parts) > 3 and re.fullmatch(r"\w+", parts[3]) else time.strftime("%Y%m%d_%H%M%S")
    return parts[1], length, stamp


def is_jpeg(data):
    return data[:2] == b"\xff\xd8" and b"\xff\xd9" in data[-32:]


def printable(line):
    """Serial text made safe for any console (noise after a lost photo can be binary)."""
    return "".join(c if " " <= c <= "~" else "?" for c in line.decode("ascii", errors="replace").rstrip())[:200]


def run(a):
    ser = serial.Serial(a.port, 115200, timeout=1)
    time.sleep(3)                      # board resets when the port opens; let it boot
    capture_cmd = {None: "CAP", 1: "CAP1", 2: "CAP2"}[a.cam] if a.now or a.cam else None
    if a.set_time:
        send(ser, "TIME " + time.strftime("%Y-%m-%d %H:%M:%S"))
    if a.interval:
        send(ser, f"INT {a.interval}")
    if capture_cmd:
        send(ser, capture_cmd)
    send(ser, "STATUS")

    analyse = None
    if a.analyse:
        # mushroom_status.py lives in camera-board/, two folders up from this copy
        sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "camera-board"))
        import mushroom_status
        cfg = mushroom_status.load_cfg()

        def analyse(paths, d):
            pair_status, results = mushroom_status.analyse_pair(paths, cfg, d)
            mushroom_status.print_result(pair_status, results)
            send(ser, f"MSTATUS {pair_status}")   # camera board passes it on to Blynk

    pair, pair_dir = {}, None
    pending = bytearray()
    print("Listening. Stop with Ctrl+C (or Thonny's Stop button).")
    while True:
        try:
            line = read_line(ser, pending)
            if not line:
                continue
            if line.startswith(b"IMG "):
                header = parse_header(line)
                if not header:
                    print(f"Garbled photo header, ignored: {printable(line)}")
                    continue
                cam, length, stamp = header
                data = read_exact(ser, length)
                if len(data) == length and is_jpeg(data):
                    try:
                        day = f"{stamp[0:4]}-{stamp[4:6]}-{stamp[6:8]}" if stamp[:8].isdigit() else "no_rtc"
                        pair_dir = os.path.join(a.out, day)
                        os.makedirs(pair_dir, exist_ok=True)
                        path = os.path.join(pair_dir, f"{cam}_{stamp}.jpg")
                        with open(path, "wb") as f:
                            f.write(data)
                        fix_rotation(path, cam)
                        pair[cam] = path
                        print(f"Saved {path} ({length} bytes)")
                    except Exception as e:     # disk full, damaged picture: keep listening
                        print(f"{cam}: could not save the photo: {e}")
                    continue
                print(f"{cam}: bad photo ({len(data)} of {length} bytes), skipped")
                # If bytes were lost, the end of the set may have been read as picture data.
                end = data.find(b"CAPTURE END")
                if end < 0:
                    continue
                line = data[end:].split(b"\n")[0]

            text = printable(line)
            if text:
                print(text)
            if text.startswith("CAPTURE START"):
                pair = {}
            elif text.startswith("CAPTURE END"):
                if analyse:                    # also with no photos, so the failure is reported
                    try:
                        analyse(pair, pair_dir)
                    except serial.SerialException:
                        raise
                    except Exception as e:
                        print(f"Analysis failed: {e}")
                pair = {}
                if a.once:
                    break
        except (serial.SerialException, OSError) as e:
            print(f"Serial problem: {e}. Reopening {a.port} ...")
            pair = {}
            pending.clear()
            try:
                ser.close()
            except Exception:
                pass
            while True:
                time.sleep(5)
                try:
                    ser.open()
                    time.sleep(3)
                    if a.once and capture_cmd:
                        send(ser, capture_cmd)     # the one set we were waiting for is lost
                    break
                except (serial.SerialException, OSError):
                    ser.close()
            print("Serial port open again.")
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
