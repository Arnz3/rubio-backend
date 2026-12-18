"""Selfie-kwaliteitscheck en confidence-niveaus (pure functies, zonder model testbaar)."""

from __future__ import annotations

from collections.abc import Sequence

from face_engine.config import Settings
from face_engine.types import Confidence, Face, SelfieCheck, SelfieStatus


def _side(face: Face) -> int:
    return max(face.bbox[2], face.bbox[3])


def judge_selfie(faces: Sequence[Face], settings: Settings) -> SelfieCheck:
    """Stappen 2–5 van de selfie-check (stap 1, decoderen, gebeurt in de engine).

    `faces` mag gezichten met lage detectiescore bevatten; die worden hier gefilterd.
    """
    candidates = sorted(
        (f for f in faces if f.det_score >= settings.selfie_min_det_score), key=_side, reverse=True
    )
    if not candidates:
        return SelfieCheck(SelfieStatus.NO_FACE_FOUND)
    main = candidates[0]
    others = [f for f in candidates[1:] if _side(f) >= settings.selfie_bg_face_ratio * _side(main)]
    if others:
        return SelfieCheck(SelfieStatus.MULTIPLE_FACES)
    if main.size < settings.selfie_min_face_px:
        return SelfieCheck(SelfieStatus.FACE_TOO_SMALL)
    return SelfieCheck(SelfieStatus.OK, face=main)


def confidence(score: float, settings: Settings) -> Confidence:
    if score >= settings.match_t_high:
        return "high"
    if score >= settings.match_t_low:
        return "medium"
    return "none"
