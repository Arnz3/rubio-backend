"""FaceEngine: de publieke façade. Eén instantie per proces (model laden kost seconden en ~300 MB)."""

from __future__ import annotations

import logging
import time

import numpy as np

from face_engine import quality
from face_engine.config import Settings
from face_engine.imageio import DecodedImage, ImageUnreadableError, decode
from face_engine.models import ArcFaceEmbedder, Detector, Embedder, SCRFDDetector, ensure_model
from face_engine.types import Confidence, Face, SelfieCheck, SelfieStatus

# Privacy: log enkel tellingen en tijden. Nooit afbeeldingen, embeddings of bestandsnamen.
log = logging.getLogger("face_engine")


class FaceEngine:
    def __init__(self, detector: Detector, embedder: Embedder, settings: Settings | None = None) -> None:
        self.detector = detector
        self.embedder = embedder
        self.settings = settings or Settings.from_env()

    @classmethod
    def load(
        cls,
        model: str = "buffalo_l",
        providers: list[str] | None = None,
        settings: Settings | None = None,
    ) -> FaceEngine:
        settings = settings or Settings.from_env()
        t0 = time.perf_counter()
        det_path, emb_path = ensure_model(model, settings.model_dir)
        engine = cls(
            SCRFDDetector(det_path, providers, nms_threshold=settings.nms_threshold),
            ArcFaceEmbedder(emb_path, providers),
            settings,
        )
        log.info("model %s geladen in %.0f ms", model, (time.perf_counter() - t0) * 1000)
        return engine

    def _faces(self, img: DecodedImage, threshold: float) -> list[Face]:
        dets = self.detector.detect(img.rgb, threshold)
        embs = self.embedder.embed(img.rgb, dets)
        faces = []
        for d, e in zip(dets, embs, strict=True):
            x1, y1, x2, y2 = (d.box * img.scale).tolist()
            x, y = max(0, round(x1)), max(0, round(y1))
            w = min(img.width, round(x2)) - x
            h = min(img.height, round(y2)) - y
            faces.append(Face(bbox=(x, y, w, h), det_score=d.score, embedding=e))
        return faces

    def detect(self, image_bytes: bytes) -> list[Face]:
        """Alle gezichten met det_score >= FACE_MIN_DET_SCORE. Gooit ImageUnreadableError bij kapotte data."""
        t0 = time.perf_counter()
        img = decode(image_bytes, self.settings.det_max_side)
        faces = self._faces(img, self.settings.min_det_score)
        log.debug("detect: %d gezichten in %.0f ms", len(faces), (time.perf_counter() - t0) * 1000)
        return faces

    def check_selfie(self, image_bytes: bytes) -> SelfieCheck:
        t0 = time.perf_counter()
        try:
            img = decode(image_bytes, self.settings.selfie_det_max_side)
        except ImageUnreadableError:
            log.debug("check_selfie: %s", SelfieStatus.IMAGE_UNREADABLE)
            return SelfieCheck(SelfieStatus.IMAGE_UNREADABLE)
        # Detecteer met de lagere drempel zodat achtergrondgezichten meetellen; judge_selfie filtert.
        threshold = min(self.settings.min_det_score, self.settings.selfie_min_det_score)
        result = quality.judge_selfie(self._faces(img, threshold), self.settings)
        log.debug("check_selfie: %s in %.0f ms", result.code, (time.perf_counter() - t0) * 1000)
        return result

    def confidence(self, score: float) -> Confidence:
        return quality.confidence(score, self.settings)

    @staticmethod
    def similarity(a: np.ndarray, b: np.ndarray) -> float:
        """Cosine similarity van twee genormaliseerde embeddings (= dot product)."""
        return float(np.dot(a, b))
