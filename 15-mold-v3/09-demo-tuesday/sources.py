"""Photo sources. Every source returns the path of a new timestamped JPEG in `out`, or None if there
is nothing new. Nothing is ever sent off the machine: the HTTP source only GETs from private addresses."""
import datetime as dt
import io
import ipaddress
import pathlib
import re
import socket
import subprocess
import tempfile
import time
import urllib.parse
import urllib.request

from PIL import Image, ImageOps

from demo_lib import list_images

MAX_BYTES = 15_000_000
CONTROLS_RE = re.compile(r"^[a-z0-9_]+=-?\d+(,[a-z0-9_]+=-?\d+)*$")


def stamp_name(now=None, tag="img"):
    return f"{(now or dt.datetime.now()):%Y%m%d-%H%M%S-%f}_{tag}.jpg"


def save_jpeg(data, out, tag):
    """Decode (fails on a truncated file), apply phone EXIF rotation, save with a timestamped name."""
    im = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    path = out / stamp_name(tag=tag)
    tmp = path.with_suffix(".part")
    im.save(tmp, "JPEG", quality=95)
    tmp.replace(path)
    return path


class FolderSource:
    """New images appearing in a folder (phone photos copied over, or another program writing frames)."""

    def __init__(self, folder, out, include_existing=False, prefix=""):
        self.prefix = prefix
        self.folder, self.out = pathlib.Path(folder), pathlib.Path(out)
        self.folder.mkdir(parents=True, exist_ok=True)
        if self.folder.resolve() == self.out.resolve():
            raise ValueError("watched folder and output folder must differ")
        self.done = set() if include_existing else {self._key(p) for p in list_images(self.folder)}
        self.sizes = {}

    @staticmethod
    def _key(p):
        return (p.name, p.stat().st_mtime_ns)

    def grab(self):
        for p in sorted(list_images(self.folder), key=lambda q: q.stat().st_mtime_ns):
            key, size = self._key(p), p.stat().st_size
            if key in self.done or not p.name.startswith(self.prefix):
                continue
            if size == 0 or self.sizes.get(p.name) != size:  # wait until the copy has stopped growing
                self.sizes[p.name] = size
                continue
            self.done.add(key)
            return save_jpeg(p.read_bytes(), self.out, "folder")
        return None


def check_local_url(url):
    u = urllib.parse.urlsplit(url)
    if u.scheme != "http" or not u.hostname:
        raise ValueError("only http://<local camera>/... URLs are accepted")
    for info in socket.getaddrinfo(u.hostname, u.port or 80, proto=socket.IPPROTO_TCP):
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        if not (ip.is_private or ip.is_loopback or ip.is_link_local):
            raise ValueError(f"{u.hostname} resolves to a public address; refused")
    return url


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class HttpSource:
    """HTTP snapshot URL (a phone IP-camera app, or a future ESP32-CAM web firmware)."""

    def __init__(self, url, out):
        self.url, self.out = check_local_url(url), out
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect)

    def grab(self):
        with self.opener.open(self.url, timeout=10) as r:
            data = r.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError("snapshot too large (is this a video stream rather than a single photo?)")
        return save_jpeg(data, self.out, "http")


def gst_command(source_element, pattern, frames):
    return ["gst-launch-1.0", "-q", *source_element, f"num-buffers={frames}", "!", "decodebin", "!",
            "videoconvert", "!", "jpegenc", "quality=95", "!", "multifilesink", f"location={pattern}"]


class WebcamSource:
    """Local V4L2 camera through GStreamer (no OpenCV in the venv). Reads `warmup` frames, keeps the last."""

    def __init__(self, index, out, controls=None, warmup=20):
        if controls and not CONTROLS_RE.match(controls):
            raise ValueError("controls must look like name=1,name2=300")
        self.element = ["v4l2src", f"device=/dev/video{int(index)}"]
        if controls:
            self.element.append(f"extra-controls=c,{controls}")
        self.out, self.warmup = out, warmup

    def grab(self):
        with tempfile.TemporaryDirectory() as tmp:
            cmd = gst_command(self.element, f"{tmp}/f%05d.jpg", self.warmup)
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            frames = sorted(pathlib.Path(tmp).glob("f*.jpg"))
            if r.returncode != 0 or not frames:
                raise RuntimeError(f"webcam capture failed: {r.stderr.strip()[-300:]}")
            return save_jpeg(frames[-1].read_bytes(), self.out, "webcam")


def add_source_args(ap):
    ap.add_argument("--webcam", type=int, metavar="N", help="local camera /dev/videoN")
    ap.add_argument("--url", help="http snapshot URL on the local network")
    ap.add_argument("--folder", help="watch this folder for new photos")
    ap.add_argument("--prefix", default="", help="with --folder: only file names starting with this, e.g. CAM1")
    ap.add_argument("--include-existing", action="store_true", help="with --folder: also take files already there")
    ap.add_argument("--v4l2-controls", help="with --webcam: lock settings, e.g. white_balance_automatic=0,...")
    ap.add_argument("--interval", type=float, default=2.0, help="seconds between grabs")


def make_source(a, out):
    chosen = [x for x in (a.webcam, a.url, a.folder) if x is not None]
    if len(chosen) != 1:
        raise SystemExit("choose exactly one of --webcam N, --url URL, --folder DIR")
    if a.webcam is not None:
        return WebcamSource(a.webcam, out, a.v4l2_controls)
    if a.url:
        return HttpSource(a.url, out)
    return FolderSource(a.folder, out, a.include_existing, a.prefix)
