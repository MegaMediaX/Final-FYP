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
import time

import serial


def write_atomic(path, data):
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


def run(port, out_dir, save_every):
    os.makedirs(out_dir, exist_ok=True)
    ser = serial.Serial(port, 115200, timeout=5)
    time.sleep(2)  # the board resets when the port opens
    ser.reset_input_buffer()

    last_saved = 0.0
    print("Live view running. Open live_view.html in your browser. Press Stop to end.")
    while True:
        ser.write(b"c\n")
        got_any = False
        while True:
            line = ser.readline()
            if not line:
                print("No reply from the controller, retrying.")
                break
            if line.startswith(b"IMG "):
                parts = line.decode(errors="replace").split()
                cam, length = parts[1], int(parts[2])
                data = ser.read(length)
                if len(data) != length:
                    print(f"{cam}: incomplete photo, skipped")
                    continue
                write_atomic(os.path.join(out_dir, f"latest_{cam}.jpg"), data)
                got_any = True
                if save_every and time.time() - last_saved >= save_every:
                    stamp = time.strftime("%Y%m%d_%H%M%S")
                    write_atomic(os.path.join(out_dir, f"{cam}_{stamp}.jpg"), data)
            elif line.startswith(b"CAPTURE END"):
                break
            elif line.startswith(b"ERROR"):
                print(line.decode(errors="replace").rstrip())
        if got_any and save_every and time.time() - last_saved >= save_every:
            last_saved = time.time()
            print("Saved a copy of both photos.")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("port", help="serial port, e.g. COM5")
    p.add_argument("--out", default="photos")
    p.add_argument("--save-every", type=int, default=0,
                   help="also keep a timestamped copy every N seconds (0 = never)")
    a = p.parse_args()
    run(a.port, a.out, a.save_every)
