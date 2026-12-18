"""Pure logica: zonder model."""

from __future__ import annotations

import dataclasses

import numpy as np
import pytest

from face_engine import Face, SelfieCheck, SelfieStatus, Settings
from face_engine.quality import confidence, judge_selfie

S = Settings()
EMB = np.ones(512, dtype=np.float32) / np.sqrt(512)


def face(side: int, score: float = 0.9) -> Face:
    return Face(bbox=(0, 0, side, side), det_score=score, embedding=EMB)


def test_no_face() -> None:
    assert judge_selfie([], S).code is SelfieStatus.NO_FACE_FOUND


def test_low_score_counts_as_no_face() -> None:
    assert judge_selfie([face(300, score=0.6)], S).code is SelfieStatus.NO_FACE_FOUND


def test_multiple_faces() -> None:
    assert judge_selfie([face(300), face(200)], S).code is SelfieStatus.MULTIPLE_FACES


def test_background_face_ignored() -> None:
    res = judge_selfie([face(80), face(300)], S)  # 80 < 0.3 * 300
    assert res.ok and res.face is not None and res.face.bbox[2] == 300


def test_low_score_background_face_ignored() -> None:
    assert judge_selfie([face(300), face(250, score=0.5)], S).ok


def test_too_small() -> None:
    assert judge_selfie([face(100)], S).code is SelfieStatus.FACE_TOO_SMALL


def test_ok_has_embedding() -> None:
    res = judge_selfie([face(200)], S)
    assert res.ok and res.embedding is not None and res.embedding.shape == (512,)


def test_not_ok_has_no_embedding() -> None:
    assert SelfieCheck(SelfieStatus.NO_FACE_FOUND).embedding is None


@pytest.mark.parametrize(
    ("score", "expected"), [(0.9, "high"), (0.55, "high"), (0.5, "medium"), (0.42, "medium"), (0.41, "none")]
)
def test_confidence(score: float, expected: str) -> None:
    assert confidence(score, S) == expected


def test_settings_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MATCH_T_HIGH", "0.6")
    monkeypatch.setenv("MATCH_T_LOW", "0.45")
    monkeypatch.setenv("SELFIE_MIN_FACE_PX", "128")
    s = Settings.from_env()
    assert (s.match_t_high, s.match_t_low, s.selfie_min_face_px) == (0.6, 0.45, 128)


def test_settings_reject_inverted_thresholds() -> None:
    with pytest.raises(ValueError):
        Settings(match_t_high=0.4, match_t_low=0.5)


def test_no_attribute_fields() -> None:
    """FE-PRIV-02: geen leeftijd, geslacht, emotie of andere attributen."""
    forbidden = {"age", "gender", "sex", "emotion", "leeftijd", "geslacht", "emotie", "race", "ethnicity"}
    for cls in (Face, SelfieCheck):
        names = {f.name.lower() for f in dataclasses.fields(cls)} | {n.lower() for n in dir(cls)}
        assert not names & forbidden, cls
