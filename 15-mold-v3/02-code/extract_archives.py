#!/usr/bin/env python
"""Safe extraction of the raw archives (untrusted data: regular files only, no symlinks, no path escapes,
nothing executed). Run with -I:  python -I extract_archives.py zen|mend|hash"""
import hashlib, sys, zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "01-data" / "raw"
MAN = ROOT / "01-data" / "manifests"
IMG_EXT = {".jpg", ".jpeg", ".png"}


def safe_rel(name):
    p = PurePosixPath(name.replace("\\", "/"))
    if p.is_absolute() or ".." in p.parts or not p.parts:
        return None
    return Path(*p.parts)


def extract_zen(rar=RAW / "zenodo-agaricus" / "agaricus.rar", dest=RAW / "zenodo-agaricus" / "x"):
    import libarchive
    dest.mkdir(parents=True, exist_ok=True)
    n = skipped = 0
    with libarchive.file_reader(str(rar)) as arc:
        for e in arc:
            parts = PurePosixPath(e.pathname.replace("\\", "/")).parts
            # the white-light domain (authors' domain id ab009 in specimen_groups.csv) is the folder `white/` in the archive
            if not e.isfile or len(parts) < 4 or parts[1] != "white" or Path(e.pathname).suffix.lower() not in IMG_EXT:
                skipped += 1
                continue
            rel = safe_rel("/".join(parts[1:]))
            if rel is None:
                skipped += 1
                continue
            out = dest / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            with open(out, "wb") as f:
                for b in e.get_blocks():
                    f.write(b)
            n += 1
    print(f"zen: extracted {n} white-light (ab009) images, skipped {skipped} entries")


def extract_mend(zpath=RAW / "mendeley" / "jrbx34k77g-2.zip", dest=RAW / "mendeley" / "x"):
    dest.mkdir(parents=True, exist_ok=True)
    n = 0

    def walk(z, base):
        nonlocal n
        for info in z.infolist():
            rel = safe_rel(info.filename)
            if rel is None or info.is_dir() or (info.external_attr >> 16) & 0o170000 == 0o120000:
                continue
            out = base / rel
            if rel.suffix.lower() == ".zip":  # one nested level, same rules
                out.parent.mkdir(parents=True, exist_ok=True)
                with z.open(info) as src, open(out, "wb") as f:
                    f.write(src.read())
                with zipfile.ZipFile(out) as inner:
                    walk(inner, out.parent / out.stem)
                continue
            out.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as src, open(out, "wb") as f:
                while True:
                    b = src.read(1 << 20)
                    if not b:
                        break
                    f.write(b)
            n += 1

    with zipfile.ZipFile(zpath) as z:
        walk(z, dest)
    print(f"mend: extracted {n} files")


def write_hashes():
    MAN.mkdir(parents=True, exist_ok=True)
    lines = []
    for p in [RAW / "zenodo-agaricus" / "agaricus.rar", RAW / "mendeley" / "jrbx34k77g-2.zip", RAW / "zenodo-splits" / "splits.zip"]:
        if p.exists():
            h = hashlib.sha256()
            with open(p, "rb") as f:
                for b in iter(lambda: f.read(1 << 22), b""):
                    h.update(b)
            lines.append(f"{h.hexdigest()}  {p.relative_to(RAW)}  ({p.stat().st_size} bytes)")
    (MAN / "archive-hashes.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    {"zen": extract_zen, "mend": extract_mend, "hash": write_hashes}[sys.argv[1]]()
