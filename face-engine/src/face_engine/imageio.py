"""Decoderen met EXIF-rotatie en verkleinen voor detectie."""

from __future__ import annotations

import io
import warnings
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageOps

# Grenzen tegen decompression bombs: 6000x4000 = 24 MP is normaal; 100 MP is ruim genoeg.
MAX_PIXELS = 100_000_000


class ImageUnreadableError(ValueError):
    """De bytes zijn geen (bruikbare) afbeelding."""


@dataclass(frozen=True)
class DecodedImage:
    rgb: np.ndarray  # uint8, (h, w, 3), RGB, mogelijk verkleind
    scale: float  # originele pixels per pixel van `rgb` (>= 1.0)
    width: int  # breedte van het origineel na EXIF-rotatie
    height: int  # hoogte van het origineel na EXIF-rotatie


def decode(data: bytes, max_side: int | None = None) -> DecodedImage:
    """Decodeer bytes naar RGB, corrigeer EXIF-oriëntatie en verklein tot `max_side` (lange zijde)."""
    if not data:
        raise ImageUnreadableError("leeg")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            img = Image.open(io.BytesIO(data))
            w0, h0 = img.size
            if w0 * h0 > MAX_PIXELS:
                raise ImageUnreadableError("te groot")
            if max_side and img.format == "JPEG":
                # JPEG-decoder rechtstreeks op lagere resolutie laten werken (veel sneller voor 24 MP).
                factor = max(w0, h0) / max_side
                if factor >= 2:
                    img.draft("RGB", (max(1, int(w0 / factor)), max(1, int(h0 / factor))))
            img = ImageOps.exif_transpose(img)
            img = img.convert("RGB")
    except ImageUnreadableError:
        raise
    except Exception as exc:  # PIL gooit allerlei types bij kapotte bestanden
        raise ImageUnreadableError(type(exc).__name__) from None

    # Na exif_transpose zijn breedte/hoogte mogelijk omgewisseld; draft kan verkleind hebben.
    long0 = max(w0, h0)
    scale = long0 / max(img.size)
    width = round(img.size[0] * scale)
    height = round(img.size[1] * scale)

    if max_side and max(img.size) > max_side:
        r = max_side / max(img.size)
        img = img.resize((max(1, round(img.size[0] * r)), max(1, round(img.size[1] * r))), Image.BILINEAR)
        scale = long0 / max(img.size)

    return DecodedImage(rgb=np.asarray(img, dtype=np.uint8), scale=scale, width=width, height=height)
