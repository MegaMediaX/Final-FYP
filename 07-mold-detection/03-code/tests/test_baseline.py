import datetime as dt

import numpy as np

from molddet.baseline import Sample, build_baseline
from molddet.config import load_config

CFG = load_config(None)


def _sample(scale=1.0, noise=0.0, seed=0, shape=(4, 4)):
    rng = np.random.default_rng(seed)
    base = np.linspace(0.1, 0.4, shape[0] * shape[1]).reshape(shape)[..., None] * np.array([1.0, 0.8, 0.6])
    m = (base * scale * (1 + noise * rng.standard_normal(base.shape))).astype(np.float32)
    return Sample(m=m, tex=np.full(shape, 0.1, np.float32), valid=np.ones(shape, bool),
                  tau=0.0, gains=np.ones(3), veil=0.0)


def test_baseline_is_median_and_gain_invariant_in_global_mode():
    scales = [1.0, 1.2, 0.8, 1.0, 1.1, 0.9]
    samples = tuple(_sample(s) for s in scales)
    b = build_baseline(samples, CFG, "global", dt.datetime(2026, 1, 1))
    assert b.B.shape == (4, 4, 3)
    # relative sub-cell pattern preserved despite per-frame gain
    np.testing.assert_allclose(b.B[..., 0] / b.B[0, 0, 0], samples[0].m[..., 0] / samples[0].m[0, 0, 0], rtol=1e-4)
    assert b.valid.all()
    assert np.all(b.noise < 1e-4)


def test_noise_estimate_scales_with_noise():
    quiet = build_baseline(tuple(_sample(noise=0.01, seed=i) for i in range(6)), CFG, "global", dt.datetime(2026, 1, 1))
    loud = build_baseline(tuple(_sample(noise=0.05, seed=i) for i in range(6)), CFG, "global", dt.datetime(2026, 1, 1))
    assert np.median(loud.noise) > 2 * np.median(quiet.noise)


def test_subcell_invalid_if_valid_in_fewer_than_half():
    samples = []
    for i in range(6):
        s = _sample(seed=i)
        v = s.valid.copy()
        if i < 4:
            v[0, 0] = False
        samples.append(Sample(s.m, s.tex, v, s.tau, s.gains, s.veil))
    b = build_baseline(tuple(samples), CFG, "global", dt.datetime(2026, 1, 1))
    assert not b.valid[0, 0] and b.valid[1, 1]


def test_card_baselines_are_medians():
    samples = tuple(Sample(s.m, s.tex, s.valid, tau, np.array([1.0, 2.0, 3.0]) * g, v)
                    for s, tau, g, v in zip([_sample()] * 3, [0.0, 0.1, 0.5], [1, 1, 1], [0.0, 0.02, 0.04]))
    b = build_baseline(samples, CFG, "card", dt.datetime(2026, 1, 1))
    assert b.tau == 0.1 and b.veil == 0.02
    np.testing.assert_allclose(b.gains, [1, 2, 3])
