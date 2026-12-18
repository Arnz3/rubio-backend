"""Rubio face-engine: gezichten vinden en vergelijken. Pure library: geen HTTP, geen database."""

from face_engine.config import Settings
from face_engine.engine import FaceEngine
from face_engine.imageio import ImageUnreadableError
from face_engine.types import Confidence, Face, SelfieCheck, SelfieStatus

__all__ = [
    "Confidence",
    "Face",
    "FaceEngine",
    "ImageUnreadableError",
    "SelfieCheck",
    "SelfieStatus",
    "Settings",
]
