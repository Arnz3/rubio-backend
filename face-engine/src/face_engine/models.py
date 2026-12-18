"""ONNX-modellen: detector (SCRFD) en embedder (ArcFace), plus modelbeheer.

Bewust een eigen dunne laag rond onnxruntime i.p.v. het `insightface`-pakket: minder afhankelijkheden,
en een ander (commercieel gelicentieerd) model inpluggen is enkel een nieuwe `Detector`/`Embedder`.
Alleen detectie- en herkenningsmodel worden geladen; attribuutmodellen (leeftijd/geslacht) nooit.
"""

from __future__ import annotations

import logging
import shutil
import tempfile
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import cv2
import numpy as np
import onnxruntime as ort

log = logging.getLogger("face_engine")


@dataclass(frozen=True)
class ModelSpec:
    url: str
    detector: str
    embedder: str


MODELS: dict[str, ModelSpec] = {
    # InsightFace pretrained: enkel niet-commercieel gebruik! Zie docs/06-Beslissingen.md (B10).
    "buffalo_l": ModelSpec(
        url="https://github.com/deepinsight/insightface/releases/download/v0.7/buffalo_l.zip",
        detector="det_10g.onnx",
        embedder="w600k_r50.onnx",
    ),
}


def ensure_model(name: str, model_dir: Path) -> tuple[Path, Path]:
    """Geef paden naar detector en embedder; download eenmalig als ze ontbreken."""
    if name not in MODELS:
        raise ValueError(f"onbekend model {name!r}; kies uit {sorted(MODELS)}")
    spec = MODELS[name]
    target = model_dir / name
    det, emb = target / spec.detector, target / spec.embedder
    if det.exists() and emb.exists():
        return det, emb
    target.mkdir(parents=True, exist_ok=True)
    log.info("model %s downloaden", name)
    with tempfile.TemporaryDirectory() as tmp:
        zpath = Path(tmp) / "model.zip"
        with urllib.request.urlopen(spec.url, timeout=120) as r, open(zpath, "wb") as f:  # noqa: S310
            shutil.copyfileobj(r, f)
        with zipfile.ZipFile(zpath) as z:
            for member in z.namelist():
                base = Path(member).name
                if base in (spec.detector, spec.embedder):
                    with z.open(member) as src, open(target / base, "wb") as dst:
                        shutil.copyfileobj(src, dst)
    if not (det.exists() and emb.exists()):
        raise RuntimeError(f"model {name} onvolledig na download")
    return det, emb


def _session(path: Path, providers: list[str] | None) -> ort.InferenceSession:
    opts = ort.SessionOptions()
    opts.log_severity_level = 3
    return ort.InferenceSession(str(path), sess_options=opts, providers=providers or ["CPUExecutionProvider"])


@dataclass(frozen=True)
class Detection:
    box: np.ndarray  # (4,) x1, y1, x2, y2 in pixels van de invoer
    score: float
    kps: np.ndarray  # (5, 2) landmarks: ogen, neus, mondhoeken


class Detector(Protocol):
    def detect(self, rgb: np.ndarray, threshold: float) -> list[Detection]: ...


class Embedder(Protocol):
    dim: int

    def embed(self, rgb: np.ndarray, detections: list[Detection]) -> np.ndarray: ...


def _nms(boxes: np.ndarray, scores: np.ndarray, thresh: float) -> list[int]:
    x1, y1, x2, y2 = boxes.T
    areas = (x2 - x1 + 1) * (y2 - y1 + 1)
    order = scores.argsort()[::-1]
    keep: list[int] = []
    while order.size > 0:
        i = int(order[0])
        keep.append(i)
        xx1 = np.maximum(x1[i], x1[order[1:]])
        yy1 = np.maximum(y1[i], y1[order[1:]])
        xx2 = np.minimum(x2[i], x2[order[1:]])
        yy2 = np.minimum(y2[i], y2[order[1:]])
        inter = np.maximum(0.0, xx2 - xx1 + 1) * np.maximum(0.0, yy2 - yy1 + 1)
        iou = inter / (areas[i] + areas[order[1:]] - inter)
        order = order[1:][iou <= thresh]
    return keep


class SCRFDDetector:
    """SCRFD (det_10g) met dynamische invoergrootte (veelvoud van 32)."""

    strides = (8, 16, 32)
    num_anchors = 2

    def __init__(self, path: Path, providers: list[str] | None = None, nms_threshold: float = 0.4) -> None:
        self.session = _session(path, providers)
        self.input_name = self.session.get_inputs()[0].name
        self.output_names = [o.name for o in self.session.get_outputs()]
        if len(self.output_names) != 9:
            raise ValueError("verwacht een SCRFD-model met keypoints (9 outputs)")
        self.nms_threshold = nms_threshold
        self._centers: dict[tuple[int, int, int], np.ndarray] = {}

    def _anchor_centers(self, h: int, w: int, stride: int) -> np.ndarray:
        key = (h, w, stride)
        if key not in self._centers:
            c = np.stack(np.mgrid[:h, :w][::-1], axis=-1).astype(np.float32)
            c = (c * stride).reshape(-1, 2)
            self._centers[key] = np.repeat(c, self.num_anchors, axis=0)
        return self._centers[key]

    def detect(self, rgb: np.ndarray, threshold: float) -> list[Detection]:
        h, w = rgb.shape[:2]
        ih, iw = max(32, -(-h // 32) * 32), max(32, -(-w // 32) * 32)
        padded = np.zeros((ih, iw, 3), dtype=np.float32)
        padded[:h, :w] = rgb
        blob = ((padded - 127.5) / 128.0).transpose(2, 0, 1)[None]
        outs = self.session.run(self.output_names, {self.input_name: blob})

        all_scores, all_boxes, all_kps = [], [], []
        for idx, stride in enumerate(self.strides):
            scores = outs[idx][:, 0]
            deltas = outs[idx + 3] * stride
            kdeltas = outs[idx + 6] * stride
            centers = self._anchor_centers(ih // stride, iw // stride, stride)
            pos = np.where(scores >= threshold)[0]
            if pos.size == 0:
                continue
            c, d, k = centers[pos], deltas[pos], kdeltas[pos].reshape(-1, 5, 2)
            boxes = np.concatenate([c - d[:, :2], c + d[:, 2:]], axis=1)
            kps = c[:, None, :] + k
            all_scores.append(scores[pos])
            all_boxes.append(boxes)
            all_kps.append(kps)
        if not all_scores:
            return []
        scores = np.concatenate(all_scores)
        boxes = np.concatenate(all_boxes)
        kps = np.concatenate(all_kps)
        keep = _nms(boxes, scores, self.nms_threshold)
        dets = []
        for i in keep:
            b = boxes[i].copy()
            b[[0, 2]] = b[[0, 2]].clip(0, w)
            b[[1, 3]] = b[[1, 3]].clip(0, h)
            if b[2] - b[0] < 2 or b[3] - b[1] < 2:
                continue
            dets.append(Detection(box=b, score=float(scores[i]), kps=kps[i]))
        return dets


# Referentiepunten van ArcFace voor een 112x112-uitsnede.
ARCFACE_DST = np.array(
    [[38.2946, 51.6963], [73.5318, 51.5014], [56.0252, 71.7366], [41.5493, 92.3655], [70.7299, 92.2041]],
    dtype=np.float32,
)


def similarity_transform(src: np.ndarray, dst: np.ndarray) -> np.ndarray:
    """Umeyama: 2x3 matrix (schaal, rotatie, translatie) die src zo goed mogelijk op dst legt."""
    src = src.astype(np.float64)
    dst = dst.astype(np.float64)
    mu_s, mu_d = src.mean(0), dst.mean(0)
    s, d = src - mu_s, dst - mu_d
    cov = d.T @ s / len(src)
    u, sig, vt = np.linalg.svd(cov)
    e = np.eye(2)
    if np.linalg.det(u) * np.linalg.det(vt) < 0:
        e[1, 1] = -1
    r = u @ e @ vt
    scale = np.trace(np.diag(sig) @ e) / s.var(0).sum()
    t = mu_d - scale * r @ mu_s
    return np.hstack([scale * r, t[:, None]]).astype(np.float32)


def align(rgb: np.ndarray, kps: np.ndarray, size: int = 112) -> np.ndarray:
    m = similarity_transform(kps, ARCFACE_DST * (size / 112.0))
    return cv2.warpAffine(rgb, m, (size, size), borderValue=0.0)


class ArcFaceEmbedder:
    """ArcFace (w600k_r50): 112x112 RGB → 512-d, L2-genormaliseerd."""

    dim = 512

    def __init__(self, path: Path, providers: list[str] | None = None, batch_size: int = 8) -> None:
        self.session = _session(path, providers)
        self.input_name = self.session.get_inputs()[0].name
        self.batch_size = batch_size

    def embed(self, rgb: np.ndarray, detections: list[Detection]) -> np.ndarray:
        if not detections:
            return np.zeros((0, self.dim), dtype=np.float32)
        crops = np.stack([align(rgb, d.kps) for d in detections]).astype(np.float32)
        blob = ((crops - 127.5) / 127.5).transpose(0, 3, 1, 2)
        parts = [
            self.session.run(None, {self.input_name: blob[i : i + self.batch_size]})[0]
            for i in range(0, len(blob), self.batch_size)
        ]
        emb = np.concatenate(parts).astype(np.float32)
        emb /= np.linalg.norm(emb, axis=1, keepdims=True).clip(min=1e-12)
        return emb
