"""Hashing and duplicate helpers for the v3 manifest pipeline (file data only, no learned model)."""
import hashlib
import re
from datetime import datetime

import numpy as np
from PIL import Image

HASH_SIDE = 256
EXIF_DT_TAGS = (36867, 36868, 306)  # DateTimeOriginal, Digitized, DateTime
_NAME_TS = re.compile(r"(20\d{2})[-_]?(\d{2})[-_]?(\d{2})[-_]?(\d{2})(\d{2})(\d{2})")
_POP8 = np.array([bin(i).count("1") for i in range(256)], dtype=np.uint8)


def sha256_file(path, bs=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(bs), b""):
            h.update(b)
    return h.hexdigest()


def dihedral(a):
    """The 8 rotation/flip variants of a square array (identity first)."""
    out = []
    for k in range(4):
        r = np.rot90(a, k)
        out.append(r)
        out.append(r[:, ::-1])
    return out


def dhash64(gray_img):
    """64-bit difference hash of a PIL 'L' image: 9x8 resize, left<right comparisons."""
    s = np.asarray(gray_img.resize((9, 8), Image.LANCZOS), dtype=np.int16)
    bits = (s[:, 1:] > s[:, :-1]).ravel()
    v = 0
    for b in bits:
        v = (v << 1) | int(b)
    return v


def dhash_variants(path):
    """Return (list of 8 python ints, width, height, exif_epoch_or_None). Raises on unreadable images."""
    with Image.open(path) as im:
        w, h = im.size
        exif_ts = None
        try:
            ex = im.getexif()
            vals = [ex.get(t) for t in (306,)]
            try:
                sub = ex.get_ifd(0x8769)
                vals = [sub.get(36867), sub.get(36868)] + vals
            except Exception:
                pass
            for v in vals:
                if v:
                    try:
                        exif_ts = datetime.strptime(str(v).strip()[:19], "%Y:%m:%d %H:%M:%S").timestamp()
                        break
                    except ValueError:
                        continue
        except Exception:
            exif_ts = None
        im.draft("L", (HASH_SIDE * 2, HASH_SIDE * 2))
        g = im.convert("L").resize((HASH_SIDE, HASH_SIDE), Image.BOX)
    arr = np.asarray(g)
    hs = [dhash64(Image.fromarray(np.ascontiguousarray(v))) for v in dihedral(arr)]
    return hs, w, h, exif_ts


def name_timestamp(name):
    """Epoch from a timestamp embedded in a file name (e.g. IMG20230519140627_01.jpg), else None."""
    m = _NAME_TS.search(name)
    if not m:
        return None
    try:
        return datetime(*map(int, m.groups())).timestamp()
    except ValueError:
        return None


def last_number(name):  # (name kept for imports; returns the FIRST number in the file name)
    m = re.findall(r"\d+", name.rsplit(".", 1)[0])
    return int(m[0]) if m else None  # first digit run: 'IMG_3036 3.jpg' -> 3036, 'DSCF0047.JPG' -> 47


def popcount64(x):
    x = np.ascontiguousarray(x, dtype=np.uint64)
    if hasattr(np, "bitwise_count"):
        return np.bitwise_count(x).astype(np.uint8)
    return _POP8[x.view(np.uint8)].reshape(x.shape + (8,)).sum(-1, dtype=np.uint8)


def near_pairs(H, thr, chunk=8):
    """H: (n,8) uint64 variant hashes. Returns (i, j, d) arrays, i<j, d = min Hamming between the
    identity hash of i and each of the 8 dihedral variants of j (covers every rotation/flip relation
    between two copies), d <= thr. Chunked; memory ~ chunk*n*8*8 bytes."""
    H = np.asarray(H, dtype=np.uint64)
    n = len(H)
    I, J, D = [], [], []
    for i0 in range(0, n, chunk):
        i1 = min(n, i0 + chunk)
        x = H[i0:i1, None, 0:1] ^ H[None, i0:, :]  # (c, n-i0, 8)
        d = popcount64(x).min(-1)
        ii, jj = np.nonzero(d <= thr)
        gi, gj = ii + i0, jj + i0
        keep = gj > gi
        I.append(gi[keep]); J.append(gj[keep]); D.append(d[ii, jj][keep])
    if not I:
        return np.zeros(0, int), np.zeros(0, int), np.zeros(0, int)
    return np.concatenate(I), np.concatenate(J), np.concatenate(D)


class UF:
    def __init__(self, n):
        self.p = list(range(n))

    def find(self, a):
        while self.p[a] != a:
            self.p[a] = self.p[self.p[a]]
            a = self.p[a]
        return a

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[max(ra, rb)] = min(ra, rb)

    def groups(self):
        g = {}
        for i in range(len(self.p)):
            g.setdefault(self.find(i), []).append(i)
        return g
