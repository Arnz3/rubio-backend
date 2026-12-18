"""Hulpfuncties voor evals en kalibratie op een gelabelde testset (zie evals/README.md).

Niet nodig in productie. Logt niets van afbeeldingen of embeddings.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from face_engine.engine import FaceEngine
from face_engine.imageio import ImageUnreadableError

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".heic", ".webp"}


def images(folder: Path, pattern: str = "*") -> list[Path]:
    return sorted(p for p in folder.glob(pattern) if p.suffix.lower() in IMAGE_EXT)


@dataclass
class Labels:
    by_person: dict[str, set[str]] = field(default_factory=lambda: defaultdict(set))
    hard: set[str] = field(default_factory=set)  # eventfoto's met tag "hard"

    @classmethod
    def read(cls, path: Path) -> Labels:
        out = cls()
        with open(path, newline="") as f:
            for row in csv.DictReader(f):
                out.by_person[row["persoon"].strip()].add(row["filename"].strip())
                if "hard" in (row.get("tag") or "").lower():
                    out.hard.add(row["filename"].strip())
        return out


@dataclass
class EventIndex:
    names: list[str]  # bestandsnaam per gezicht
    embeddings: np.ndarray  # (n_faces, 512)
    photos: list[str]  # alle eventfoto's, ook die zonder gezicht

    @classmethod
    def build(cls, engine: FaceEngine, event_dir: Path) -> EventIndex:
        names: list[str] = []
        embs: list[np.ndarray] = []
        photos = images(event_dir)
        for p in photos:
            try:
                faces = engine.detect(p.read_bytes())
            except ImageUnreadableError:
                continue
            for f in faces:
                names.append(p.name)
                embs.append(f.embedding)
        arr = np.stack(embs) if embs else np.zeros((0, 512), dtype=np.float32)
        return cls(names=names, embeddings=arr, photos=[p.name for p in photos])

    def best_scores(self, query: np.ndarray) -> dict[str, float]:
        """Beste cosine similarity per foto (zoals de SQL-query: DISTINCT ON picture_id)."""
        best: dict[str, float] = {}
        for name, s in zip(self.names, (self.embeddings @ query).tolist(), strict=True):
            if s > best.get(name, -1.0):
                best[name] = s
        return best


def selfies(people_dir: Path, person: str) -> list[Path]:
    return images(people_dir / person, "selfie_*")
