"""Fake controller byte streams for tests and demos. Produces exactly what the controller prints."""
from __future__ import annotations

import io
import pathlib
import random

from PIL import Image

BOOT = b"ets Jun  8 2016 00:22:57\r\nrst:0x1 (POWERON_RESET)\r\nFYP CAPTURE CONTROLLER READY. Send 'c' to take one photo from each camera.\r\n"


def make_jpeg(seed: int = 0, size: tuple[int, int] = (640, 480), image: Image.Image | None = None) -> bytes:
    """A real decodable JPEG: the given image resized, or a noisy green-brown bed."""
    if image is None:
        rng = random.Random(seed)
        base = (60 + rng.randint(0, 20), 90 + rng.randint(0, 20), 50 + rng.randint(0, 20))
        image = Image.effect_noise(size, 30).convert("RGB")
        image = Image.blend(Image.new("RGB", size, base), image, 0.25)
    buf = io.BytesIO()
    image.convert("RGB").resize(size).save(buf, "JPEG", quality=85)
    return buf.getvalue()


def frame_bytes(camera: str, jpeg: bytes, declared_len: int | None = None, done: bool = True) -> bytes:
    n = len(jpeg) if declared_len is None else declared_len
    return f"IMG {camera} {n}\n".encode() + jpeg + (f"DONE {camera}\n".encode() if done else b"")


def capture_set(jpegs: dict[str, bytes | None]) -> bytes:
    """One 'c' command: CAPTURE START, per camera either a frame or an ERROR line, CAPTURE END.
    A None jpeg models `ERROR CAMn no reply to CAPTURE`."""
    out = b"CAPTURE START\n"
    for cam, jpeg in jpegs.items():
        out += frame_bytes(cam, jpeg) if jpeg is not None else f"ERROR {cam} no reply to CAPTURE\n".encode()
    return out + b"CAPTURE END\n"


def stalled_frame(camera: str, jpeg: bytes, sent: int) -> bytes:
    """Controller stall: header declares len(jpeg), only `sent` bytes follow, then an ERROR line."""
    left = len(jpeg) - sent
    return (f"IMG {camera} {len(jpeg)}\n".encode() + jpeg[:sent]
            + f"ERROR {camera} stalled with {left} bytes left\n".encode())


def build_stream(cycles: int = 3, cameras: tuple[str, ...] = ("CAM1",), images: list[Image.Image] | None = None,
                 boot: bool = True) -> bytes:
    out = BOOT if boot else b""
    for i in range(cycles):
        shots = {}
        for j, cam in enumerate(cameras):
            img = images[(i + j) % len(images)] if images else None
            shots[cam] = make_jpeg(seed=i * 10 + j, image=img)
        out += capture_set(shots)
    return out


def main(argv: list[str] | None = None) -> int:
    import argparse
    p = argparse.ArgumentParser(description="Write a fake controller byte stream to a file.")
    p.add_argument("--out", required=True)
    p.add_argument("--images", help="folder of sample images to cycle through (default: synthetic)")
    p.add_argument("--cycles", type=int, default=3)
    p.add_argument("--cameras", default="CAM1")
    a = p.parse_args(argv)
    imgs = None
    if a.images:
        files = sorted(f for f in pathlib.Path(a.images).iterdir() if f.suffix.lower() in (".jpg", ".jpeg", ".png"))
        imgs = [Image.open(f) for f in files] or None
    data = build_stream(a.cycles, tuple(a.cameras.split(",")), imgs)
    pathlib.Path(a.out).write_bytes(data)
    print(f"wrote {len(data)} bytes, {a.cycles} capture set(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
