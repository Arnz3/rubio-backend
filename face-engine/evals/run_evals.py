"""Eval-runner voor face-engine.

Leest evals/cases.yaml, draait elke case en print per id PASS / FAIL / SKIP.
Exitcode 1 als een gedraaide case faalt.

    FACE_EVAL_DATA=~/rubio-evaldata uv run python evals/run_evals.py [--priority must]

Zonder evaldata draaien enkel de cases die geen echte gezichten nodig hebben (FE-PRIV-02), tenzij
`--synthetic`: dan worden FE-SC-*, FE-EMB-*, FE-PERF-* en FE-PRIV-01 gedraaid op gegenereerde
testbeelden (scikit-image astronaut, publiek domein). Dat is een rooktest, geen vervanging van echte data.
"""

from __future__ import annotations

import argparse
import dataclasses
import io
import logging
import os
import re
import sys
import time
from collections.abc import Callable
from pathlib import Path

import numpy as np
import yaml
from PIL import Image

from face_engine import Face, FaceEngine, SelfieCheck, SelfieStatus
from face_engine.evaluation import EventIndex, Labels, images, selfies

DATA = Path(os.environ.get("FACE_EVAL_DATA", "~/rubio-evaldata")).expanduser()
CASES = yaml.safe_load((Path(__file__).parent / "cases.yaml").read_text())

Result = tuple[bool, str]  # (geslaagd, gemeten waarde als tekst)


class Skip(Exception):
    pass


def jpeg(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "JPEG", quality=90)
    return buf.getvalue()


# ---------- bronnen: echte data of synthetisch ----------


class Source:
    def __init__(self, synthetic: bool) -> None:
        self.synthetic = synthetic
        self.has_data = (DATA / "labels.csv").exists()
        self._edge: dict[str, bytes] | None = None

    def need_data(self) -> None:
        if not self.has_data:
            raise Skip(f"geen evaldata in {DATA}")

    def edge(self, name: str) -> bytes:
        p = DATA / "edge" / name
        if p.exists():
            return p.read_bytes()
        if not self.synthetic:
            raise Skip(f"{p} ontbreekt")
        if self._edge is None:
            self._edge = synthetic_edge()
        if name not in self._edge:
            raise Skip(f"geen synthetische versie van {name}")
        return self._edge[name]

    def selfie_samples(self, n: int) -> list[bytes]:
        if self.has_data:
            paths = images(DATA / "people", "*/selfie_*")
            if paths:
                return [paths[i % len(paths)].read_bytes() for i in range(n)]
        if not self.synthetic:
            raise Skip("geen selfies")
        return [self.edge("selfie.jpg")] * n

    def event_samples(self) -> list[bytes]:
        if self.has_data:
            paths = images(DATA / "event")
            if paths:
                return [p.read_bytes() for p in paths]
        if not self.synthetic:
            raise Skip("geen eventfoto's")
        return [self.edge("group.jpg")]


def synthetic_edge() -> dict[str, bytes]:
    from skimage import data

    a = Image.fromarray(data.astronaut())
    big = a.resize((1280, 1280))
    two = Image.new("RGB", (1600, 800))
    two.paste(a.resize((800, 800)), (0, 0))
    two.paste(a.resize((800, 800)).transpose(Image.FLIP_LEFT_RIGHT), (800, 0))
    bg = big.copy()
    bg.paste(a.resize((300, 300)), (960, 960))
    group = Image.new("RGB", (2400, 1600), (40, 40, 40))
    rng = np.random.default_rng(1)
    for _ in range(8):  # typische groepsfoto; detect kost ~60 ms extra per gezicht op CPU
        s = int(rng.integers(150, 420))
        group.paste(a.resize((s, s)), (int(rng.integers(0, 2400 - s)), int(rng.integers(0, 1600 - s))))
    rot = Image.new("RGB", (1280, 1600), (90, 90, 90))
    rot.paste(big, (0, 320))
    exif = Image.Exif()
    exif[0x0112] = 6
    buf = io.BytesIO()
    rot.transpose(Image.ROTATE_90).save(buf, "JPEG", exif=exif.tobytes())
    selfie = jpeg(big)
    return {
        "selfie.jpg": selfie,
        "no_face.jpg": jpeg(Image.fromarray(data.coffee())),
        "two_faces.jpg": jpeg(two),
        "tiny_face.jpg": jpeg(a),
        "corrupt.jpg": selfie[:300] + b"\x00" * 300,
        "rotated_exif.jpg": buf.getvalue(),
        "selfie_with_background_person.jpg": jpeg(bg),
        "group.jpg": jpeg(group),
    }


# ---------- kwaliteit ----------


class Quality:
    def __init__(self, engine: FaceEngine, src: Source) -> None:
        src.need_data()
        self.engine = engine
        self.labels = Labels.read(DATA / "labels.csv")
        t0 = time.perf_counter()
        self.index = EventIndex.build(engine, DATA / "event")
        print(
            f"# index: {len(self.index.photos)} eventfoto's, {len(self.index.names)} gezichten, "
            f"{len(self.labels.by_person)} personen ({time.perf_counter() - t0:.0f} s)"
        )
        self.cache: dict[tuple[str, int], tuple[set[str], set[str]] | None] = {}

    def found(self, person: str, nr: int = 0) -> tuple[set[str], set[str]] | None:
        """(high, medium) voor selfie nr van persoon; None als selfie ontbreekt of niet ok is."""
        key = (person, nr)
        if key not in self.cache:
            paths = selfies(DATA / "people", person)
            res: tuple[set[str], set[str]] | None = None
            if len(paths) > nr:
                check = self.engine.check_selfie(paths[nr].read_bytes())
                if check.ok and check.embedding is not None:
                    best = self.index.best_scores(check.embedding)
                    conf = {n: self.engine.confidence(s) for n, s in best.items()}
                    res = (
                        {n for n, c in conf.items() if c == "high"},
                        {n for n, c in conf.items() if c == "medium"},
                    )
                else:
                    res = (set(), set())
            self.cache[key] = res
        return self.cache[key]

    def recall(self, subset: set[str] | None = None, nr: int = 0) -> list[float]:
        out = []
        for person, truth in self.labels.by_person.items():
            t = truth & subset if subset is not None else truth
            r = self.found(person, nr)
            if not t or r is None:
                continue
            out.append(len((r[0] | r[1]) & t) / len(t))
        return out

    def precision(self, level: int) -> list[float]:
        out = []
        for person, truth in self.labels.by_person.items():
            r = self.found(person)
            if r and r[level]:
                out.append(len(r[level] & truth) / len(r[level]))
        return out


def mean(xs: list[float]) -> float:
    if not xs:
        raise Skip("geen meetpunten")
    return float(np.mean(xs))


# ---------- runner ----------


def build_cases(engine: FaceEngine, src: Source) -> dict[str, Callable[[], Result]]:
    q: Quality | None = None

    def quality() -> Quality:
        nonlocal q
        if q is None:
            q = Quality(engine, src)
        return q

    def q01() -> Result:
        v = mean(quality().recall())
        return v >= 0.90, f"{v:.3f}"

    def q02() -> Result:
        v = mean(quality().precision(0))
        return v >= 0.97, f"{v:.3f}"

    def q03() -> Result:
        p = quality().precision(1)
        v = mean(p) if p else 1.0
        return v >= 0.70, f"{v:.3f}"

    def q04() -> Result:
        hard = quality().labels.hard
        if not hard:
            raise Skip("geen foto's met tag hard in labels.csv")
        v = mean(quality().recall(subset=hard))
        return v >= 0.70, f"{v:.3f}"

    def q05() -> Result:
        qq = quality()
        diffs = []
        for person in qq.labels.by_person:
            a, b = qq.found(person, 0), qq.found(person, 1)
            truth = qq.labels.by_person[person]
            if a is None or b is None or not truth:
                continue
            ra, rb = len((a[0] | a[1]) & truth) / len(truth), len((b[0] | b[1]) & truth) / len(truth)
            diffs.append(abs(ra - rb))
        v = mean(diffs)
        return v <= 0.10, f"{v:.3f}"

    def sc(name: str, code: SelfieStatus) -> Callable[[], Result]:
        def run() -> Result:
            res = engine.check_selfie(src.edge(name))
            return res.code is code, str(res.code)

        return run

    def sc05() -> Result:
        data = src.edge("rotated_exif.jpg")
        res = engine.check_selfie(data)
        if not res.ok or res.face is None:
            return False, str(res.code)
        w, h = Image.open(io.BytesIO(data)).size
        orient = Image.open(io.BytesIO(data)).getexif().get(0x0112, 1)
        if orient in (5, 6, 7, 8):
            w, h = h, w
        x, y, bw, bh = res.face.bbox
        inside = x >= 0 and y >= 0 and x + bw <= w and y + bh <= h
        return inside, f"ok, bbox {res.face.bbox} in {w}x{h}"

    def emb01() -> Result:
        norms: list[float] = []
        for b in src.event_samples() + src.selfie_samples(5):
            norms += [float(np.linalg.norm(f.embedding)) for f in engine.detect(b)]
            if len(norms) >= 100:
                break
        if not norms:
            raise Skip("geen gezichten")
        v = max(abs(n - 1) for n in norms[:100])
        return v < 1e-3, f"max {v:.2e} over {min(len(norms), 100)} gezichten"

    def emb02() -> Result:
        b = src.selfie_samples(1)[0]
        e1, e2 = engine.check_selfie(b).embedding, engine.check_selfie(b).embedding
        if e1 is None or e2 is None:
            raise Skip("selfie niet ok")
        v = float(e1 @ e2)
        return v > 0.9999, f"{v:.6f}"

    def resized(b: bytes, size: tuple[int, int]) -> bytes:
        return jpeg(Image.open(io.BytesIO(b)).resize(size))

    def p95(fn: Callable[[bytes], object], b: bytes, n: int) -> float:
        fn(b)  # opwarmen
        ts = []
        for _ in range(n):
            t0 = time.perf_counter()
            fn(b)
            ts.append((time.perf_counter() - t0) * 1000)
        return float(np.percentile(ts, 95))

    def perf01() -> Result:
        img = Image.open(io.BytesIO(src.selfie_samples(1)[0]))
        r = 1280 / max(img.size)
        v = p95(
            engine.check_selfie,
            resized(src.selfie_samples(1)[0], (round(img.width * r), round(img.height * r))),
            30,
        )
        return v < 400, f"p95 {v:.0f} ms"

    def perf02() -> Result:
        v = p95(engine.detect, resized(src.event_samples()[0], (6000, 4000)), 10)
        return v < 1500, f"p95 {v:.0f} ms"

    def priv01() -> Result:
        buf = io.StringIO()
        handler = logging.StreamHandler(buf)
        handler.setLevel(logging.DEBUG)
        root = logging.getLogger()
        old = root.level
        root.addHandler(handler)
        root.setLevel(logging.DEBUG)
        try:
            samples = src.selfie_samples(20)
            for b in samples:
                engine.check_selfie(b)
        finally:
            root.removeHandler(handler)
            root.setLevel(old)
        text = buf.getvalue()
        names = [p.name for p in images(DATA / "people", "*/selfie_*")] if src.has_data else []
        bad = []
        if any(n in text for n in names) or re.search(r"\.(jpe?g|png|heic|webp)\b", text, re.I):
            bad.append("bestandsnaam")
        if re.search(r"[A-Za-z0-9+/]{40,}={0,2}", text):
            bad.append("base64")
        if re.search(r"(-?\d+(\.\d+)?(e-?\d+)?[,\s]+){8,}", text):
            bad.append("float-reeks")
        return not bad, ", ".join(bad) or f"schoon ({len(text.splitlines())} logregels)"

    def priv02() -> Result:
        forbidden = {"age", "gender", "sex", "emotion", "leeftijd", "geslacht", "emotie", "race", "ethnicity"}
        names = {f.name.lower() for cls in (Face, SelfieCheck) for f in dataclasses.fields(cls)}
        names |= {n.lower() for cls in (Face, SelfieCheck) for n in dir(cls)}
        hit = names & forbidden
        return not hit, f"velden: {sorted(hit) or 'geen attributen'}"

    return {
        "FE-Q-01": q01,
        "FE-Q-02": q02,
        "FE-Q-03": q03,
        "FE-Q-04": q04,
        "FE-Q-05": q05,
        "FE-SC-01": sc("no_face.jpg", SelfieStatus.NO_FACE_FOUND),
        "FE-SC-02": sc("two_faces.jpg", SelfieStatus.MULTIPLE_FACES),
        "FE-SC-03": sc("tiny_face.jpg", SelfieStatus.FACE_TOO_SMALL),
        "FE-SC-04": sc("corrupt.jpg", SelfieStatus.IMAGE_UNREADABLE),
        "FE-SC-05": sc05,
        "FE-SC-06": sc("selfie_with_background_person.jpg", SelfieStatus.OK),
        "FE-EMB-01": emb01,
        "FE-EMB-02": emb02,
        "FE-PERF-01": perf01,
        "FE-PERF-02": perf02,
        "FE-PRIV-01": priv01,
        "FE-PRIV-02": priv02,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--priority", choices=["must", "should", "all"], default="all")
    ap.add_argument("--model", default="buffalo_l")
    ap.add_argument(
        "--synthetic", action="store_true", help="gegenereerde testbeelden als evaldata ontbreekt"
    )
    ap.add_argument("--only", nargs="*", help="enkel deze ids")
    args = ap.parse_args()

    engine = FaceEngine.load(model=args.model)
    src = Source(args.synthetic)
    cases = build_cases(engine, src)
    counts = {"PASS": 0, "FAIL": 0, "SKIP": 0}
    print(f"# model {args.model}, T_high={engine.settings.match_t_high}, T_low={engine.settings.match_t_low}")
    for case in CASES:
        cid = case["id"]
        if args.priority != "all" and case["priority"] != args.priority:
            continue
        if args.only and cid not in args.only:
            continue
        fn = cases.get(cid)
        try:
            if fn is None:
                raise Skip("nog geen implementatie")
            ok, value = fn()
            status = "PASS" if ok else "FAIL"
        except Skip as s:
            status, value = "SKIP", str(s)
        counts[status] += 1
        print(f"{status:4}  {cid:10}  [{case['priority']}]  {case['title']}  ->  {value}")
    print(f"# {counts['PASS']} pass, {counts['FAIL']} fail, {counts['SKIP']} skip")
    return 1 if counts["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
