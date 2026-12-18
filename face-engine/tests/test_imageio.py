from __future__ import annotations

import numpy as np
import pytest
from PIL import Image

from face_engine.imageio import ImageUnreadableError, decode
from face_engine.models import ARCFACE_DST, similarity_transform

from .conftest import jpeg


def test_corrupt(corrupt: bytes) -> None:
    with pytest.raises(ImageUnreadableError):
        decode(corrupt)


@pytest.mark.parametrize("data", [b"", b"niet een afbeelding", b"\xff\xd8\xff" + b"\x00" * 50])
def test_garbage(data: bytes) -> None:
    with pytest.raises(ImageUnreadableError):
        decode(data)


def test_exif_rotation(rotated_exif: bytes) -> None:
    img = decode(rotated_exif)
    assert (img.width, img.height) == (1280, 1600)  # rechtop na EXIF-rotatie
    assert img.rgb.shape == (1600, 1280, 3)


def test_downscale_keeps_original_dims() -> None:
    big = jpeg(Image.new("RGB", (6000, 4000), (10, 20, 30)))
    img = decode(big, max_side=1920)
    assert max(img.rgb.shape[:2]) == 1920
    assert (img.width, img.height) == (6000, 4000)
    assert img.scale == pytest.approx(6000 / 1920)


def test_png_and_rgba() -> None:
    import io

    buf = io.BytesIO()
    Image.new("RGBA", (300, 200), (1, 2, 3, 128)).save(buf, "PNG")
    img = decode(buf.getvalue())
    assert img.rgb.shape == (200, 300, 3)


def test_similarity_transform_identity() -> None:
    m = similarity_transform(ARCFACE_DST, ARCFACE_DST)
    assert m[:, :2] == pytest.approx(np.eye(2), abs=1e-5)
    assert m[:, 2] == pytest.approx([0, 0], abs=1e-4)


def test_similarity_transform_scale_shift() -> None:
    src = ARCFACE_DST * 2 + 10
    m = similarity_transform(src, ARCFACE_DST)
    mapped = src @ m[:, :2].T + m[:, 2]
    assert mapped == pytest.approx(ARCFACE_DST, abs=1e-3)
