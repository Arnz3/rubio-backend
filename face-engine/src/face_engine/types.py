"""Publieke datatypes. Bewust géén velden voor leeftijd, geslacht, emotie of attributen (FE-PRIV-02)."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Literal

import numpy as np

Confidence = Literal["high", "medium", "none"]


class SelfieStatus(StrEnum):
    OK = "ok"
    NO_FACE_FOUND = "NO_FACE_FOUND"
    MULTIPLE_FACES = "MULTIPLE_FACES"
    FACE_TOO_SMALL = "FACE_TOO_SMALL"
    IMAGE_UNREADABLE = "IMAGE_UNREADABLE"


@dataclass(frozen=True)
class Face:
    bbox: tuple[int, int, int, int]  # x, y, w, h in pixels van het origineel (na EXIF-rotatie)
    det_score: float
    embedding: np.ndarray = field(repr=False)  # float32, shape (512,), norm ≈ 1.0

    @property
    def size(self) -> int:
        """Kleinste zijde van de bbox in pixels."""
        return min(self.bbox[2], self.bbox[3])


@dataclass(frozen=True)
class SelfieCheck:
    code: SelfieStatus
    face: Face | None = None

    @property
    def ok(self) -> bool:
        return self.code is SelfieStatus.OK

    @property
    def embedding(self) -> np.ndarray | None:
        return self.face.embedding if self.face is not None else None
