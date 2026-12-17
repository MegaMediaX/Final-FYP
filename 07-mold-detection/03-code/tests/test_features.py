import numpy as np

from molddet.config import load_config
from molddet.features import linearise_lut, subcell_stats, subcell_mask, cell_valid_counts

CFG = load_config(None)


def _img(val=(100, 150, 200), h=32, w=48):
    return np.broadcast_to(np.array(val, np.uint8), (h, w, 3)).copy()


def test_lut_gamma():
    lut = linearise_lut(2.2)
    assert lut.shape == (256,)
    assert lut[0] == 0 and abs(lut[255] - 1) < 1e-6
    assert abs(lut[128] - (128 / 255) ** 2.2) < 1e-5


def test_uniform_subcell_mean_matches_lut():
    s = subcell_stats(_img(), CFG, roi=(0, 0, 48, 32))
    lut = linearise_lut(2.2)
    assert s.mu.shape == (2, 3, 3)
    np.testing.assert_allclose(s.mu[0, 0], lut[[100, 150, 200]], rtol=1e-5)
    assert np.all(s.sd < 1e-6)
    assert s.valid.all()


def test_no_grayscale_channels_independent():
    img = _img()
    img[:16, :16] = (250 - 10, 20, 20)
    s = subcell_stats(img, CFG, roi=(0, 0, 48, 32))
    assert s.mu[0, 0, 0] > 10 * s.mu[0, 0, 1]


def test_clipped_subcell_invalid():
    img = _img()
    img[:16, :16] = 255
    s = subcell_stats(img, CFG, roi=(0, 0, 48, 32))
    assert not s.valid[0, 0] and s.valid[0, 1]


def test_dark_subcell_invalid():
    img = _img()
    img[16:, 16:32] = 0
    s = subcell_stats(img, CFG, roi=(0, 0, 48, 32))
    assert not s.valid[1, 1]


def test_few_clipped_pixels_excluded_but_valid():
    img = _img()
    img[0, :8] = 255  # 8/256 = 3 % clipped, below 5 %
    s = subcell_stats(img, CFG, roi=(0, 0, 48, 32))
    lut = linearise_lut(2.2)
    assert s.valid[0, 0]
    np.testing.assert_allclose(s.mu[0, 0], lut[[100, 150, 200]], rtol=1e-5)


def test_texture_positive_for_noisy():
    rng = np.random.default_rng(0)
    img = np.clip(_img().astype(int) + rng.integers(-20, 20, (32, 48, 3)), 1, 240).astype(np.uint8)
    s = subcell_stats(img, CFG, roi=(0, 0, 48, 32))
    assert (s.tex > 0.05).all()


def test_roi_offset():
    img = np.zeros((64, 64, 3), np.uint8) + 100
    img[16:32, 16:32] = (200, 100, 50)
    s = subcell_stats(img, CFG, roi=(16, 16, 32, 32))
    assert s.mu.shape == (1, 1, 3)
    assert s.mu[0, 0, 0] > s.mu[0, 0, 2]


def test_mask_rect_marks_touching_subcells():
    m = subcell_mask((2, 3), (0, 0, 48, 32), [[20, 2, 22, 4]], 16)
    assert m.tolist() == [[False, True, False], [False, False, False]]


def test_cell_valid_counts():
    valid = np.ones((10, 10), bool)
    valid[0, 0] = False
    counts = cell_valid_counts(valid, 5)
    assert counts.tolist() == [[24, 25], [25, 25]]
