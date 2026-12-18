"""Configuratie uit omgevingsvariabelen. Drempels komen uit de kalibratie, niet uit code."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _f(name: str, default: float) -> float:
    raw = os.environ.get(name)
    return float(raw) if raw not in (None, "") else default


def _i(name: str, default: int) -> int:
    raw = os.environ.get(name)
    return int(raw) if raw not in (None, "") else default


def _model_dir() -> Path:
    return Path(os.environ.get("FACE_MODEL_DIR", "~/.insightface/models")).expanduser()


@dataclass(frozen=True)
class Settings:
    match_t_high: float = 0.55
    match_t_low: float = 0.42
    min_det_score: float = 0.5
    selfie_min_det_score: float = 0.7
    selfie_min_face_px: int = 112
    selfie_bg_face_ratio: float = 0.3
    det_max_side: int = 1920
    selfie_det_max_side: int = 640
    nms_threshold: float = 0.4
    model_dir: Path = field(default_factory=_model_dir)

    def __post_init__(self) -> None:
        if not 0.0 < self.match_t_low <= self.match_t_high <= 1.0:
            raise ValueError("verwacht 0 < MATCH_T_LOW <= MATCH_T_HIGH <= 1")

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            match_t_high=_f("MATCH_T_HIGH", cls.match_t_high),
            match_t_low=_f("MATCH_T_LOW", cls.match_t_low),
            min_det_score=_f("FACE_MIN_DET_SCORE", cls.min_det_score),
            selfie_min_det_score=_f("SELFIE_MIN_DET_SCORE", cls.selfie_min_det_score),
            selfie_min_face_px=_i("SELFIE_MIN_FACE_PX", cls.selfie_min_face_px),
            selfie_bg_face_ratio=_f("SELFIE_BG_FACE_RATIO", cls.selfie_bg_face_ratio),
            det_max_side=_i("FACE_DET_MAX_SIDE", cls.det_max_side),
            selfie_det_max_side=_i("SELFIE_DET_MAX_SIDE", cls.selfie_det_max_side),
        )
