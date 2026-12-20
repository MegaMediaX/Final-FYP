#!/usr/bin/env python3
"""Write camera_board_final/secrets.h. You type the Wi-Fi and the device key; nothing is shown or printed.

    python3 make_secrets.py
"""
import getpass
import os
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "firmware/final/camera_board_final/secrets.h"


def c_string(text: str) -> str:
    """A C string literal. Non-printable and non-ASCII bytes as three-digit octal."""
    out = ""
    for b in text.encode("utf-8"):
        c = chr(b)
        out += "\\" + c if c in '\\"?' else c if 32 <= b < 127 else "\\%03o" % b
    return '"' + out + '"'


def main() -> None:
    if OUT.exists() and input(f"{OUT} exists. Replace it? Type yes: ") != "yes":
        sys.exit("Nothing changed.")
    ssid = input("Wi-Fi name (2.4 GHz): ")
    password = getpass.getpass("Wi-Fi password (hidden): ")
    key = getpass.getpass("Device key from add-device (hidden): ").strip()
    device = input("Device id [board1]: ").strip() or "board1"
    if not ssid or not re.fullmatch(r"[0-9a-f]{64}", key):
        sys.exit("Not written: the Wi-Fi name is empty, or the key is not 64 characters 0-9 a-f.")
    certificate = (HERE / "isrg-root-x1.pem").read_text()
    values = [("WIFI_SSID", ssid), ("WIFI_PASS", password), ("SERVER_URL", "https://oradion.tech/chamber"),
              ("DEVICE_ID", device), ("DEVICE_KEY", key), ("SERVER_CA", certificate)]
    fd = os.open(OUT, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    os.fchmod(fd, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write("// Private. Never commit, zip or share.\n")
        f.writelines(f"#define {name} {c_string(value)}\n" for name, value in values)
    print(f"Written: {OUT}")


if __name__ == "__main__":
    main()
