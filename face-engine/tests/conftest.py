"""Testfoto's worden bij elke run gegenereerd uit `skimage.data.astronaut()` (NASA, publiek domein).

Zo staan er geen gezichten in git. Echte evaldata staat buiten de repo (FACE_EVAL_DATA).
"""

from __future__ import annotations

import io

import numpy as np
import pytest
from PIL import Image
from skimage import data

from face_engine import FaceEngine


def jpeg(img: Image.Image, **kw: object) -> bytes:
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=92, **kw)
    return buf.getvalue()


def _astronaut(size: int) -> Image.Image:
    return Image.fromarray(data.astronaut()).resize((size, size), Image.BICUBIC)


@pytest.fixture(scope="session")
def selfie() -> bytes:
    """Testfoto 1: één groot gezicht (~220 px) op 1280 px."""
    return jpeg(_astronaut(1280))


@pytest.fixture(scope="session")
def group() -> bytes:
    """Testfoto 2: twee even grote gezichten naast elkaar."""
    canvas = Image.new("RGB", (1600, 800), (40, 40, 40))
    a = _astronaut(800)
    canvas.paste(a, (0, 0))
    canvas.paste(a.transpose(Image.FLIP_LEFT_RIGHT), (800, 0))
    return jpeg(canvas)


@pytest.fixture(scope="session")
def no_face() -> bytes:
    """Testfoto 3: geen gezicht."""
    return jpeg(Image.fromarray(data.coffee()))


@pytest.fixture(scope="session")
def tiny_face() -> bytes:
    return jpeg(_astronaut(512))  # gezicht ~90 px < 112


@pytest.fixture(scope="session")
def with_background_person() -> bytes:
    canvas = _astronaut(1280)
    canvas.paste(_astronaut(300), (960, 960))  # gezicht ~50 px, < 30% van het hoofdgezicht
    return jpeg(canvas)


@pytest.fixture(scope="session")
def rotated_exif() -> bytes:
    """Pixels 90° gedraaid opgeslagen, met EXIF Orientation=6 (zoals een telefoon in portretstand)."""
    canvas = Image.new("RGB", (1280, 1600), (90, 90, 90))
    canvas.paste(_astronaut(1280), (0, 320))
    stored = canvas.transpose(Image.ROTATE_90)  # 1600 x 1280, gezicht ligt op zijn kant
    exif = Image.Exif()
    exif[0x0112] = 6  # Orientation: 90° rechtsom draaien om rechtop te tonen
    return jpeg(stored, exif=exif.tobytes())


@pytest.fixture(scope="session")
def corrupt(selfie: bytes) -> bytes:
    return selfie[:200] + b"\x00" * 200


@pytest.fixture(scope="session")
def engine() -> FaceEngine:
    try:
        return FaceEngine.load()
    except Exception as exc:  # geen netwerk en geen lokaal model
        pytest.skip(f"model niet beschikbaar: {exc}")


@pytest.fixture
def unit() -> np.ndarray:
    v = np.random.default_rng(0).normal(size=512).astype(np.float32)
    return v / np.linalg.norm(v)
