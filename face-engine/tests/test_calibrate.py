from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np

spec = importlib.util.spec_from_file_location(
    "calibrate", Path(__file__).parents[1] / "scripts" / "calibrate.py"
)
assert spec and spec.loader
calibrate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(calibrate)


def test_choose_thresholds() -> None:
    rng = np.random.default_rng(0)
    pos_scores = rng.normal(0.65, 0.08, 500)
    neg_scores = rng.normal(0.10, 0.10, 5000)
    scores = np.concatenate([pos_scores, neg_scores])
    pos = np.concatenate([np.ones(500, bool), np.zeros(5000, bool)])
    grid = np.round(np.arange(0.20, 0.801, 0.01), 2)
    rows = calibrate.sweep(scores, pos, 500, grid)
    t_high, t_low = calibrate.choose(scores, pos, rows, 0.97, 0.70)
    assert t_high is not None and t_low is not None
    assert 0.2 <= t_low <= t_high <= 0.6
    hi = next(r for r in rows if r["t"] == t_high)
    assert hi["precision"] >= 0.97
    assert calibrate.band_precision(scores, pos, t_low, t_high) >= 0.70


def test_choose_none_when_unreachable() -> None:
    scores = np.array([0.9, 0.9])
    pos = np.array([True, False])
    rows = calibrate.sweep(scores, pos, 1, np.array([0.5, 0.8]))
    assert calibrate.choose(scores, pos, rows, 0.97, 0.7) == (None, None)
