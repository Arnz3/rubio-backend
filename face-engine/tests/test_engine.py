"""Met het echte model (buffalo_l). Wordt overgeslagen als het model niet te laden is."""

from __future__ import annotations

import logging
import re

import numpy as np
import pytest

from face_engine import FaceEngine, ImageUnreadableError, SelfieStatus

pytestmark = pytest.mark.model


def test_selfie_ok(engine: FaceEngine, selfie: bytes) -> None:
    res = engine.check_selfie(selfie)
    assert res.ok, res.code
    assert res.embedding is not None and res.embedding.dtype == np.float32 and res.embedding.shape == (512,)


def test_no_face(engine: FaceEngine, no_face: bytes) -> None:
    assert engine.check_selfie(no_face).code is SelfieStatus.NO_FACE_FOUND


def test_multiple_faces(engine: FaceEngine, group: bytes) -> None:
    assert engine.check_selfie(group).code is SelfieStatus.MULTIPLE_FACES


def test_tiny_face(engine: FaceEngine, tiny_face: bytes) -> None:
    assert engine.check_selfie(tiny_face).code is SelfieStatus.FACE_TOO_SMALL


def test_corrupt(engine: FaceEngine, corrupt: bytes) -> None:
    assert engine.check_selfie(corrupt).code is SelfieStatus.IMAGE_UNREADABLE
    with pytest.raises(ImageUnreadableError):
        engine.detect(corrupt)


def test_background_person_ignored(engine: FaceEngine, with_background_person: bytes) -> None:
    assert len(engine.detect(with_background_person)) == 2
    assert engine.check_selfie(with_background_person).ok


def test_exif_rotation(engine: FaceEngine, rotated_exif: bytes, selfie: bytes) -> None:
    res = engine.check_selfie(rotated_exif)
    assert res.ok and res.face is not None
    x, y, w, h = res.face.bbox
    assert x >= 0 and y >= 0 and x + w <= 1280 and y + h <= 1600
    # Zelfde gezicht als de rechte selfie, 320 px lager geplakt.
    ref = engine.check_selfie(selfie).face
    assert ref is not None
    assert abs(x - ref.bbox[0]) < 15 and abs(y - (ref.bbox[1] + 320)) < 15
    assert engine.similarity(res.face.embedding, ref.embedding) > 0.9


def test_detect_group(engine: FaceEngine, group: bytes) -> None:
    faces = engine.detect(group)
    assert len(faces) == 2
    assert all(np.isclose(np.linalg.norm(f.embedding), 1.0, atol=1e-3) for f in faces)
    left, right = sorted(faces, key=lambda f: f.bbox[0])
    assert left.bbox[0] < 800 <= right.bbox[0]
    # Gespiegeld is nog steeds dezelfde persoon.
    assert engine.similarity(left.embedding, right.embedding) > 0.8


def test_selfie_matches_event_face(engine: FaceEngine, selfie: bytes, group: bytes) -> None:
    emb = engine.check_selfie(selfie).embedding
    assert emb is not None
    best = max(engine.similarity(emb, f.embedding) for f in engine.detect(group))
    assert engine.confidence(best) == "high"


def test_deterministic(engine: FaceEngine, selfie: bytes) -> None:
    a, b = engine.check_selfie(selfie).embedding, engine.check_selfie(selfie).embedding
    assert a is not None and b is not None
    assert float(a @ b) > 0.9999


def test_bbox_in_original_pixels(engine: FaceEngine) -> None:
    from PIL import Image
    from skimage import data

    from .conftest import jpeg

    # 4000 px breed, wordt voor detectie verkleind tot 1920; bbox moet in originele pixels terugkomen.
    canvas = Image.new("RGB", (4000, 2000), (30, 30, 30))
    canvas.paste(Image.fromarray(data.astronaut()).resize((1000, 1000)), (2500, 500))
    faces = engine.detect(jpeg(canvas))
    assert len(faces) == 1
    x, y, w, h = faces[0].bbox
    assert 2500 < x < 3500 and 500 < y < 1500 and 120 < w < 400


def test_no_sensitive_logs(
    engine: FaceEngine, selfie: bytes, group: bytes, caplog: pytest.LogCaptureFixture
) -> None:
    """FE-PRIV-01: geen bestandsnaam, base64 of lange float-reeksen in logs."""
    with caplog.at_level(logging.DEBUG):
        for _ in range(3):
            engine.check_selfie(selfie)
            engine.detect(group)
    text = "\n".join(r.getMessage() for r in caplog.records)
    assert caplog.records, "verwacht minstens tellingen/tijden in de logs"
    assert not re.search(r"[A-Za-z0-9+/]{40,}={0,2}", text)
    assert not re.search(r"(-?\d+\.\d+[,\s]+){8,}", text)
    assert ".jpg" not in text.lower()
