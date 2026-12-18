import csv, subprocess, sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from clustering import choose_mode, cluster_dataset, guard_stats
from imgdedup import UF, dhash_variants, near_pairs, sha256_file
import imgdedup

CODE = Path(__file__).resolve().parent.parent


def make_img(path, seed, size=(64, 48), asym=True):
    rng = np.random.default_rng(seed)
    a = rng.integers(0, 255, (size[1], size[0], 3), dtype=np.uint8)
    Image.fromarray(a).save(path, quality=95)
    return path


def rec(path, gcls, sha, **kw):
    r = dict(path=path, gcls=gcls, sha=sha, folder="f", specimen_id="", seed="", ts=None, num=None, block="")
    r.update(kw)
    return r


def test_dhash_rotation_flip_invariant_pairing(tmp_path):
    a = make_img(tmp_path / "a.png", 1)
    im = Image.open(a)
    im.transpose(Image.ROTATE_90).save(tmp_path / "b.png")
    im.transpose(Image.FLIP_LEFT_RIGHT).save(tmp_path / "c.png")
    other = make_img(tmp_path / "o.png", 2)
    H = np.array([dhash_variants(p)[0] for p in (a, tmp_path / "b.png", tmp_path / "c.png", other)], dtype=np.uint64)
    i, j, d = near_pairs(H, 6)
    pairs = {(int(x), int(y)) for x, y in zip(i, j)}
    assert (0, 1) in pairs and (0, 2) in pairs
    assert not any(3 in p for p in pairs)


def test_popcount_and_exact_hash(tmp_path):
    assert int(imgdedup.popcount64(np.array([0b1011], dtype=np.uint64))[0]) == 3
    p = make_img(tmp_path / "x.png", 3)
    q = tmp_path / "y.png"
    q.write_bytes(p.read_bytes())
    assert sha256_file(p) == sha256_file(q)


def test_union_find():
    u = UF(5)
    u.union(0, 1); u.union(3, 1)
    assert sorted(map(sorted, u.groups().values())) == [[0, 1, 3], [2], [4]]


def test_cross_class_duplicates_dropped_with_all_copies():
    recs = [rec("a", "healthy", "s1"), rec("b", "bb", "s1"), rec("c", "healthy", "s1"), rec("d", "bb", "s2")]
    res = cluster_dataset("D-ZEN", recs, np.array([2]), np.array([3]), np.array([8]))
    dropped = {i for i, _ in res["dropped"]}
    assert dropped == {0, 1, 2}  # a,b exact cross-class; c is a copy of a
    assert [recs[i]["path"] for c in res["clusters"] for i in c] == ["d"]


def test_same_class_near_dups_and_specimen_merge_and_mixed_drop():
    recs = [rec("a", "bb", "1", specimen_id="7"), rec("b", "bb", "2", specimen_id="8"), rec("c", "bb", "3", specimen_id="7"),
            rec("d", "cw", "4", specimen_id="9"), rec("e", "cw", "5", specimen_id="9"), rec("f", "db", "6", specimen_id="9")]
    res = cluster_dataset("D-ZEN", recs, np.array([1]), np.array([3]), np.array([7]))
    # a,c share specimen 7; the near pair b-d is cross-class (d=7 > 6) so it is neither dropped nor merged
    groups = sorted(sorted(recs[i]["path"] for i in c) for c in res["clusters"])
    assert groups == [["a", "c"], ["b"]]
    assert {i for i, _ in res["dropped"]} == {3, 4, 5}  # specimen 9 spans cw and db


def test_proximity_time_and_number():
    recs = [rec("a", "healthy", "1", ts=0.0), rec("b", "healthy", "2", ts=500.0), rec("c", "healthy", "3", ts=2000.0),
            rec("d", "healthy", "4", num=1), rec("e", "healthy", "5", num=4), rec("f", "healthy", "6", num=9)]
    e = np.zeros(0, int)
    res = cluster_dataset("D-HF", recs, e, e, e, mode="full")
    groups = sorted(sorted(recs[i]["path"] for i in c) for c in res["clusters"])
    assert groups == [["a", "b"], ["c"], ["d", "e"], ["f"]]
    res = cluster_dataset("D-HF", recs, e, e, e, mode="fallback")
    assert len(res["clusters"]) == 6  # proximity off in fallback


def test_guard_and_mode_choice():
    recs = [rec(f"p{i}", "healthy", f"s{i}") for i in range(100)]
    pi = np.arange(0, 20); pj = pi + 1; pd = np.full(20, 4)
    full = cluster_dataset("D-MEND", recs, pi, pj, pd, mode="full")
    fb = cluster_dataset("D-MEND", recs, pi, pj, pd, mode="fallback")
    st = cluster_dataset("D-MEND", recs, pi, pj, pd, mode="structural")
    gf, gb, gs = (guard_stats(recs, x) for x in (full, fb, st))
    assert gf["triggered"] and max(len(c) for c in full["clusters"]) == 21
    assert not gb["triggered"] and choose_mode(gf, gb, gs) == "fallback"
    ok = cluster_dataset("D-MEND", recs, pi[:0], pj[:0], pd[:0], mode="full")
    assert not guard_stats(recs, ok)["triggered"]


def write_clusters(path, rows, split_col):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["dataset", "cluster_key", "cls", "path"] + (["cls_split"] if split_col else []))
        w.writerows(rows)


def test_make_splits_cls_split_optional(tmp_path):
    base = [["D-X", f"k{i}", "healthy" if i < 10 else "mold", f"p{i}"] for i in range(20)]
    write_clusters(tmp_path / "a.csv", base, False)
    ext = [r + ["" if r[0] != "D-M" else "z"] for r in base]
    write_clusters(tmp_path / "b.csv", ext, True)  # empty cls_split -> plain cls
    for n in "ab":
        subprocess.run([sys.executable, "-I", str(CODE / "make_splits.py"), str(tmp_path / f"{n}.csv"), str(tmp_path / n)], check=True, capture_output=True)
    assert (tmp_path / "a/split.csv").read_text() == (tmp_path / "b/split.csv").read_text()
    # stratified by cls_split: three Mendeley folders each get their own TRAIN/VAL/TEST allocation
    rows = [["D-M", f"k{i}", "healthy" if i < 10 else "mold", f"p{i}", ["healthy", "single-infected", "mixed-infected"][0 if i < 10 else 1 + i % 2]] for i in range(30)]
    write_clusters(tmp_path / "c.csv", rows, True)
    subprocess.run([sys.executable, "-I", str(CODE / "make_splits.py"), str(tmp_path / "c.csv"), str(tmp_path / "c")], check=True, capture_output=True)
    sp = list(csv.DictReader(open(tmp_path / "c/split.csv")))
    for f3 in ("healthy", "single-infected", "mixed-infected"):
        got = {s["split"] for s, r in zip(sp, rows) if r[4] == f3}
        assert got == {"TRAIN", "VAL", "TEST"}
