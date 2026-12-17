"""ESP32-CAM (OV2640) JPEG emulation for the synthetic generator.

The firmware (00-inbox-raw/extracted/Fyp-balamand/camerascode/camerascode_camera/camerascode_camera.ino)
sets `config.jpeg_quality = 12` and FRAMESIZE_VGA. On the esp32-camera driver the scale is 0-63 and LOWER is
better (it is the OV2640 QS register). PIL / libjpeg use 1-95 where HIGHER is better, so "12" on the PIL scale
(used by v1) is far harsher than the real camera (review H6).

QUALITY MAPPING CHOSEN (an assumption, not a measurement; no camera JPEG exists in the repo yet):
the OV2640 QS register scales a fixed base quantisation table roughly linearly. We model
    scale_percent = QS * ESP32_SCALE_PER_QS            (3.33 % per QS unit)
    table = clip(floor((AnnexK_base * scale_percent + 50) / 100), 1, 255)     (libjpeg's own formula)
so QS = 12 -> 40 % -> libjpeg quality 80, QS = 63 -> 210 % -> very coarse (libjpeg ~ 24).
The chroma subsampling is 4:2:2 (PIL subsampling=1), which is what the OV2640 JPEG engine outputs (an assumption
to confirm from the SOF0 header). As soon as one real CAM1 JPEG exists, call `tables_from_jpeg(path)` and pass
the result as `qtables=`/`subsampling=` to `encode_esp32`: that replaces both assumptions with the real values.
"""
from __future__ import annotations

import io
import pathlib

import numpy as np
from PIL import Image, JpegImagePlugin

ESP32_JPEG_QUALITY = 12          # value in camerascode_camera.ino
ESP32_SCALE_PER_QS = 10.0 / 3.0  # modelled table scale (percent of the Annex K base table) per QS unit
SUBSAMPLING_422 = 1              # PIL code: 0 = 4:4:4, 1 = 4:2:2, 2 = 4:2:0

_BASE = None


def _base_tables() -> list[list[int]]:
    """Annex K tables (as PIL/libjpeg emit them at quality 50, i.e. scale 100 %), file (zigzag) order."""
    global _BASE
    if _BASE is None:
        b = io.BytesIO()
        Image.new("RGB", (16, 16)).save(b, "JPEG", quality=50)
        im = Image.open(io.BytesIO(b.getvalue()))
        _BASE = [[int(v) for v in im.quantization[i]] for i in (0, 1)]
    return _BASE


def esp32_scale_percent(qs: float) -> float:
    return float(qs) * ESP32_SCALE_PER_QS


def libjpeg_equivalent(qs: float) -> int:
    """libjpeg quality (1-100) whose table scale equals the modelled ESP32 scale for this QS."""
    s = esp32_scale_percent(qs)
    q = (200 - s) / 2 if s <= 100 else 5000 / s
    return int(round(min(100, max(1, q))))


def esp32_qtables(qs: float = ESP32_JPEG_QUALITY) -> list[list[int]]:
    s = esp32_scale_percent(qs)
    return [[int(min(255, max(1, (v * s + 50) // 100))) for v in t] for t in _base_tables()]


def tables_from_jpeg(path) -> tuple[list[list[int]], int]:
    """Read DQT tables and chroma subsampling from a real camera JPEG (design 8.2 item 1)."""
    with Image.open(pathlib.Path(path)) as im:
        tables = [[int(v) for v in im.quantization[i]] for i in sorted(im.quantization)][:2]
        sub = JpegImagePlugin.get_sampling(im)
    return tables, sub


def encode_esp32(rgb: np.ndarray, qs: float = ESP32_JPEG_QUALITY, qtables=None,
                 subsampling: int = SUBSAMPLING_422) -> bytes:
    """Encode an HxWx3 uint8 RGB array as a baseline JPEG with OV2640-like tables."""
    tables = qtables if qtables is not None else esp32_qtables(qs)
    buf = io.BytesIO()
    Image.fromarray(np.ascontiguousarray(rgb)).save(buf, "JPEG", qtables=tables, subsampling=subsampling,
                                                    optimize=False)
    return buf.getvalue()
