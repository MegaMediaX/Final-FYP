# live_view.py
# Live view of both cameras. Keeps asking the camera controller for photos and
# overwrites photos/latest_CAM1.jpg and photos/latest_CAM2.jpg each time.
# Open live_view.html (in this folder) in a browser to watch both cameras.
#
# Run in Thonny's Shell:
#   %Run live_view.py COM5
# Optional: also keep a copy every N seconds in photos/ (e.g. every 10 minutes):
#   %Run live_view.py COM5 --save-every 600
# Stop with Thonny's red Stop button.
#
# Speed: the cameras send over 115200-baud wires, so expect a new pair about
# every 2 to 3 seconds. It is a slow live view, not video.

import argparse
import os
import re
import time

import serial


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


def write_atomic(path, data):
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


def run(port, out_dir, save_every):
    os.makedirs(out_dir, exist_ok=True)
    ser = serial.Serial(port, 115200, timeout=1)
    time.sleep(2)  # the board resets when the port opens
    ser.reset_input_buffer()

    last_saved = 0.0
    pending = bytearray()
    print("Live view running. Open live_view.html in your browser. Press Stop to end.")
    while True:
        try:
            if not ser.is_open:
                ser.open()
                time.sleep(2)
                print("Serial port open again.")
            ser.write(b"c\n")
            got_any = False
            quiet_since = time.monotonic()
            while True:
                line = read_line(ser, pending)
                if not line:
                    if time.monotonic() - quiet_since < 10:
                        continue
                    print("No reply from the controller, retrying.")
                    break
                quiet_since = time.monotonic()
                if line.startswith(b"IMG "):
                    header = parse_header(line)
                    if not header:
                        print(f"Garbled photo header, ignored: {printable(line)}")
                        continue
                    cam, length, _ = header
                    data = read_exact(ser, length)
                    quiet_since = time.monotonic()
                    if len(data) != length or not is_jpeg(data):
                        print(f"{cam}: incomplete photo, skipped")
                        if b"CAPTURE END" in data:
                            break
                        continue
                    try:
                        write_atomic(os.path.join(out_dir, f"latest_{cam}.jpg"), data)
                        got_any = True
                        if save_every and time.time() - last_saved >= save_every:
                            stamp = time.strftime("%Y%m%d_%H%M%S")
                            write_atomic(os.path.join(out_dir, f"{cam}_{stamp}.jpg"), data)
                    except OSError as e:       # e.g. the browser has the file open
                        print(f"{cam}: could not write the photo: {e}")
                elif line.startswith(b"CAPTURE END"):
                    break
                elif line.startswith(b"ERROR"):
                    print(printable(line))
            if got_any and save_every and time.time() - last_saved >= save_every:
                last_saved = time.time()
                print("Saved a copy of both photos.")
        except (serial.SerialException, OSError) as e:
            print(f"Serial problem: {e}. Retrying in 5 s ...")
            pending.clear()
            try:
                ser.close()
            except Exception:
                pass
            time.sleep(5)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("port", help="serial port, e.g. COM5")
    p.add_argument("--out", default="photos")
    p.add_argument("--save-every", type=int, default=0,
                   help="also keep a timestamped copy every N seconds (0 = never)")
    a = p.parse_args()
    run(a.port, a.out, a.save_every)
