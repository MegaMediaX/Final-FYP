"""Make the chamber photos match what the 20 Dec banks learned (run next to chamber-run, Ctrl+C stops).

CAM1: the top-left corner is blanked. It is wall outside the bed whose colour keeps changing, so the
      detector cannot see anything there.  photos/no_rtc -> photos/cam1-masked
CAM2: turned 180 degrees.  photos/no_rtc -> photos/cam2-as-trained
"""

import pathlib
import time

from PIL import Image, ImageDraw

HERE = pathlib.Path(__file__).resolve().parent
SOURCE = HERE / "photos" / "no_rtc"
CORNER = [(0, 0), (90, 0), (0, 135)]  # in the 640x480 photo
TARGETS = {"CAM1": HERE / "photos" / "cam1-masked", "CAM2": HERE / "photos" / "cam2-as-trained"}


def prepare(path: pathlib.Path, target: pathlib.Path) -> None:
    image = Image.open(path).convert("RGB")
    if path.name.startswith("CAM1"):
        ImageDraw.Draw(image).polygon(CORNER, fill=(128, 128, 128))
    else:
        image = image.rotate(180)
    partial = target / (path.stem + ".part")
    image.save(partial, "JPEG", quality=95)
    partial.rename(target / path.name)


def main() -> None:
    for folder in TARGETS.values():
        folder.mkdir(parents=True, exist_ok=True)
    seen = {p.name for p in SOURCE.glob("CAM*.jpg")}  # only photos that arrive from now on
    while True:
        for path in sorted(SOURCE.glob("CAM*.jpg"), key=lambda p: p.stat().st_mtime_ns):
            if path.name in seen or time.time() - path.stat().st_mtime < 2:  # still being written
                continue
            prepare(path, TARGETS[path.name[:4]])
            seen.add(path.name)
        time.sleep(1)


if __name__ == "__main__":
    main()
