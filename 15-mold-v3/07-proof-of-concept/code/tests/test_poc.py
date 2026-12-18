import sys, pathlib, csv, random
import numpy as np, pytest, torch
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import poc_lib as P
import poc_bank as B


def mk(ds, cluster, cls, split="VAL", path=None):
    return dict(dataset=ds, cluster_key=cluster, cls=cls, split=split, path=path or cluster, pos=int(cls != "healthy"))


# ---- rows / splits
def test_load_rows_drops_test(tmp_path):
    f = tmp_path / "s.csv"
    with open(f, "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["dataset", "cluster_key", "cls", "path", "split"])
        for i, sp in enumerate(["TRAIN", "VAL", "TEST"]): w.writerow(["D-X", f"c{i}", "healthy", f"p{i}", sp])
    assert {r["split"] for r in P.load_rows("dry", f)} == {"TRAIN", "VAL"}
    assert {r["split"] for r in P.load_rows("locked", f)} == {"TRAIN", "VAL", "TEST"}


def test_assert_split_blocks_test():
    with pytest.raises(AssertionError):
        P.assert_split_allowed([mk("D", "a", "healthy", "TEST")], "dry")


def test_leak_csv_refused_in_dry(tmp_path):
    with pytest.raises(AssertionError):
        P.leak_clusters_from_csv(tmp_path / "x.csv", "dry")


def test_subset_deterministic_and_skips():
    rows = list(range(30))
    assert P.sample_subset(rows, 20, 3) == P.sample_subset(rows, 20, 3)
    assert P.sample_subset(rows, 20, 3) != P.sample_subset(rows, 20, 4)
    assert P.sample_subset(rows, 50, 0) is None
    assert P.sample_subset(rows, None, 0) == rows
    assert P.sample_subset(rows, 20, 1) == random.Random(1).sample(rows, 20)


# ---- threshold
def test_threshold_rule_matches_v3():
    cs = [((("D", f"c{i}")), 0, float(i)) for i in range(40)]        # 40 healthy, scores 0..39
    t, n = P.threshold_for(cs)                                         # floor(2)=2 -> 3rd largest = 37
    assert (t, n) == (37.0, 40)
    t2, n2 = P.threshold_for(cs[:3])                                   # <20 clusters -> max
    assert t2 == 2.0 and n2 == 3
    with pytest.raises(ValueError):
        P.threshold_for([(("D", "a"), 1, 1.0)])


# ---- metrics
def test_metrics_perfect_and_rates():
    rows = [mk("D", f"h{i}", "healthy") for i in range(20)] + [mk("D", f"m{i}", "mold") for i in range(10)]
    sc = [float(i) * 0.01 for i in range(20)] + [5.0 + i for i in range(10)]
    m = P.metrics(rows, sc, 1.0)
    assert m["auc"] == 1.0 and m["auc_lo"] == 1.0
    assert m["recall"]["k"] == 10 and m["false_alarm"]["k"] == 0
    assert m["false_alarm"]["hi"] > 0 and m["recall"]["lo"] < 1.0
    assert m["per_class_recall"]["mold"]["n"] == 10
    assert m["photo_level"]["auc"] == 1.0


def test_cluster_mean_and_mixed_class_rejected():
    rows = [mk("D", "a", "healthy"), mk("D", "a", "healthy")]
    ct = P.cluster_table(rows, [1.0, 3.0]); assert ct[0][2] == 2.0 and ct[0][4] == 2
    with pytest.raises(AssertionError):
        P.cluster_table([mk("D", "a", "healthy"), mk("D", "a", "mold")], [1, 2])


def test_deleak_drops_whole_cluster():
    rows = [mk("D", "a", "healthy"), mk("D", "a", "healthy"), mk("D", "b", "healthy")]
    r, s = P.deleak(rows, [1, 2, 3], {("D", "a")})
    assert [x["cluster_key"] for x in r] == ["b"] and s == [3]


def test_leak_csv_parse(tmp_path):
    f = tmp_path / "l.csv"
    f.write_text("dataset,path,cls,cluster_key,nearest_train_sim,nearest_train_path,threshold,flagged\nD,p,healthy,c1,0.9,q,0.8,True\nD,p2,healthy,c2,0.1,q,0.8,False\n")
    assert P.leak_clusters_from_csv(f, "locked") == {("D", "c1")}


# ---- gate and curve
def good(auc=0.9, lo=0.8, rec=0.8, fa=0.1, npos=20, nneg=20):
    return dict(auc=auc, auc_lo=lo, recall=dict(rate=rec), false_alarm=dict(rate=fa), n_pos_clusters=npos, n_neg_clusters=nneg)


def test_gate():
    assert P.gate_verdict(good())[0] == "PASS"
    assert P.gate_verdict(good(lo=0.7))[0] == "FAIL"
    assert P.gate_verdict(good(fa=0.25))[0] == "FAIL"
    assert P.gate_verdict(good(npos=4))[0] == "INCONCLUSIVE"
    assert P.gate_verdict(good(npos=0))[0] == "NOT_APPLICABLE"


def test_n_curve_reading():
    bad, ok = good(lo=0.5), good()
    assert P.read_n_curve({"20": [bad], "50": [ok, ok], "all": [ok]}) == "50"
    assert P.read_n_curve({"20": [ok, bad], "50": [ok], "all": [ok]}) == "50"       # worst-seed CI lower bound
    assert P.read_n_curve({"20": [bad], "50": [bad], "all": [bad]}) == "not reached"
    assert P.read_n_curve({"20": [ok], "all": [ok]}) == "20"


# ---- M18K
def test_m18k_report():
    rows = [mk("D-M18K", "b1", "healthy") for _ in range(4)] + [mk("D-M18K", "b2", "healthy") for _ in range(4)]
    sc = [1, 1, 1, 1, 1, 1, 9, 9]
    r = P.m18k_report(rows, sc, 5.0)
    assert r["block_false_alarm"]["k"] == 0 and r["photo_false_alarm"]["k"] == 2
    r2 = P.m18k_report(rows, [9, 9, 9, 9, 1, 1, 1, 1], 5.0)
    assert r2["block_false_alarm"]["k"] == 1 and "NOT POSSIBLE" in r2["per_day"]
    with pytest.raises(AssertionError):
        P.m18k_report([mk("D-M18K", "b", "mold")], [1.0], 0.5)


# ---- hashes
def test_hash_file(tmp_path):
    poc = tmp_path / "poc"; (poc / "code").mkdir(parents=True); v3 = tmp_path / "v3"; (v3 / "01-data/manifests").mkdir(parents=True)
    files = {n: (v3 if n[0].isdigit() else poc) for n in P.REQUIRED_HASHED if not n.startswith("WEIGHTS:")}
    lines = []
    for n, base in files.items():
        (base / n).parent.mkdir(parents=True, exist_ok=True)
        (base / n).write_text(n); lines.append(f"{P.sha256_file(base / n)}  {n}")
    w = tmp_path / "w.bin"; w.write_text("w"); lines.append(f"{P.sha256_file(w)}  WEIGHTS:resnet50.a1_in1k")
    h = tmp_path / "h.txt"; h.write_text("\n".join(lines))
    P.check_hash_file(h, poc, v3, w)
    (poc / "PROTOCOL.md").write_text("edited")
    with pytest.raises(RuntimeError, match="mismatch"): P.check_hash_file(h, poc, v3, w)
    h.write_text("\n".join(lines[1:]))
    with pytest.raises(RuntimeError, match="lacks"): P.check_hash_file(h, poc, v3, w)


# ---- bank (CPU, synthetic)
def test_bank_size_and_scores():
    torch.manual_seed(0)
    healthy = [torch.randn(64, 16) for _ in range(5)]
    bank = B.build_bank(healthy, 0, "cpu")
    assert bank.shape == (int(320 * 0.10), 16)
    a = B.build_bank(healthy, 0, "cpu"); assert torch.equal(a, bank)               # deterministic per seed
    # all rows come from the input
    X = torch.cat(healthy); assert all((X == b).all(1).any() for b in bank)
    s_in = B.score_features(B.build_bank(healthy, 0, "cpu", frac=1.0), healthy[0], "cpu")
    assert s_in == pytest.approx(0.0, abs=1e-2)                                      # full bank reproduces its own patch
    far = healthy[0] + 50.0
    assert B.score_features(bank, far, "cpu") > B.score_features(bank, healthy[0], "cpu")


def test_score_is_max_of_nn_distance():
    bank = torch.tensor([[0.0, 0.0], [10.0, 0.0]])
    q = torch.tensor([[1.0, 0.0], [10.0, 4.0]])      # nn dists 1 and 4
    assert B.score_features(bank, q, "cpu") == pytest.approx(4.0)


def test_greedy_spreads():
    X = torch.cat([torch.zeros(50, 4), torch.ones(1, 4) * 100])
    out = B.greedy(X, 2, 0, "cpu")
    assert (out[:, 0] > 50).any() and (out[:, 0] < 50).any()


# ---- review fixes
def test_threshold_rank_text_matches_code():
    zen = [((("D", f"c{i}")), 0, float(i)) for i in range(84)]       # n=84: floor(4.2)=4 -> 5th largest = 79
    assert P.threshold_for(zen)[0] == 79.0
    mend = [((("D", f"c{i}")), 0, float(i)) for i in range(44)]      # n=44: floor(2.2)=2 -> 3rd largest = 41
    assert P.threshold_for(mend)[0] == 41.0


def _run(rows, sc, deleaked_rows, deleaked_sc, seed):
    t = 1.0
    return dict(all=P.metrics(rows, sc, t), deleaked=P.metrics(deleaked_rows, deleaked_sc, t) if deleaked_rows else None,
                n_bank_photos=20, bank_patches=1, seed=seed)


def test_summarize_deleak_one_side_empty_does_not_raise():
    import poc_score as S
    rows = [mk("D", f"h{i}", "healthy") for i in range(12)] + [mk("D", f"m{i}", "mold") for i in range(12)]
    sc = [0.1] * 12 + [5.0] * 12
    only_healthy = rows[:12]                                           # every positive cluster de-leaked
    runs = [_run(rows, sc, only_healthy, sc[:12], sd) for sd in range(5)]
    dom = {"D-X": dict(n_train_healthy_photos=30, banks_all=None,
                       configs={"20": runs, "50": [], "all": runs[:1]})}
    out = S.summarize(dom)["D-X"]
    assert out["per_N"]["20"]["summary_deleaked"] == P.DELEAK_EMPTY_SIDE
    assert "summary_all" in out["per_N"]["20"]
    assert out["verdict"]["deleaked"]["verdict"] == P.DELEAK_EMPTY_SIDE
    only_pos = rows[12:]                                               # every healthy cluster de-leaked
    runs2 = [_run(rows, sc, only_pos, sc[12:], sd) for sd in range(5)]
    dom["D-X"]["configs"] = {"20": runs2, "50": [], "all": runs2[:1]}
    assert S.summarize(dom)["D-X"]["per_N"]["20"]["summary_deleaked"] == P.DELEAK_EMPTY_SIDE
    both = [_run(rows, sc, rows, sc, sd) for sd in range(5)]           # normal case still summarised
    dom["D-X"]["configs"] = {"20": both, "50": [], "all": both[:1]}
    assert isinstance(S.summarize(dom)["D-X"]["per_N"]["20"]["summary_deleaked"], dict)


def test_has_both_sides():
    assert not P.has_both_sides(None)
    assert not P.has_both_sides(dict(n_pos_clusters=0, n_neg_clusters=3))
    assert P.has_both_sides(dict(n_pos_clusters=1, n_neg_clusters=1))


def test_locked_run_guard(tmp_path):
    poc = tmp_path
    assert P.locked_run_guard(poc, poc / "locked-run-1") is None
    assert "no locked-run" in P.locked_run_guard(poc, poc / "locked-run-1", "locked-run-1")
    (poc / "locked-run-1").mkdir()
    assert "already exists" in P.locked_run_guard(poc, poc / "locked-run-1")
    assert "already exist" in P.locked_run_guard(poc, poc / "locked-run-1b")          # a second folder name is refused
    assert P.locked_run_guard(poc, poc / "locked-run-2", "locked-run-1") is None     # crash rerun, no result.json
    (poc / "locked-run-1" / "result.json").write_text("{}")
    assert "is the run" in P.locked_run_guard(poc, poc / "locked-run-2", "locked-run-1")
    assert "not an existing" in P.locked_run_guard(poc, poc / "locked-run-2", "locked-run-9")


def test_write_order_result_before_photo_csv(tmp_path, monkeypatch):
    import poc_score as S
    order = []
    real = S.os.replace
    monkeypatch.setattr(S.os, "replace", lambda a, b: (order.append("result"), real(a, b))[1])
    orig_open = open
    def spy(f, *a, **k):
        if str(f).endswith("per-photo.csv"): order.append("csv")
        return orig_open(f, *a, **k)
    monkeypatch.setattr("builtins.open", spy)
    S.write_outputs(tmp_path, {"x": 1}, [])
    assert order == ["result", "csv"]


def test_m18k_s2_line_and_class_testable():
    rows = [mk("D-M18K", "b1", "healthy") for _ in range(4)] + [mk("D-M18K", "b2", "healthy") for _ in range(4)]
    r = P.m18k_report(rows, [1] * 8, 5.0)
    assert r["v3_S2_photo_false_alarm_le_0.15"].startswith("met")
    r2 = P.m18k_report(rows, [9, 9, 9, 9, 1, 1, 1, 1], 5.0)
    assert r2["v3_S2_photo_false_alarm_le_0.15"].startswith("not met")
    rows = [mk("D", f"h{i}", "healthy") for i in range(20)] + [mk("D", f"m{i}", "mold") for i in range(3)]
    m = P.metrics(rows, [0.0] * 20 + [5.0] * 3, 1.0)
    assert m["per_class_testable"] == {"mold": False}
