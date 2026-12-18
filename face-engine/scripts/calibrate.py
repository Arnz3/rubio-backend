"""Kalibratie: gelabelde testset → precision/recall per drempel → kalibratie.md.

    FACE_EVAL_DATA=~/rubio-evaldata uv run python scripts/calibrate.py [--out kalibratie.md]

Zelfde datastructuur als evals/README.md. Per persoon, per selfie: beste score per eventfoto.
Een (selfie, foto)-paar is positief als de persoon volgens labels.csv op die foto staat.

Voorstel voor de drempels:
- MATCH_T_HIGH = laagste drempel waarvoor precision(score >= t) >= --target-high, ook voor elke hogere t
- MATCH_T_LOW  = laagste drempel t < T_HIGH waarvoor de precision van de band [t, T_HIGH) >= --target-medium

Het rapport bevat enkel tellingen en percentages: geen bestandsnamen, geen embeddings.
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from datetime import date
from pathlib import Path

import numpy as np

from face_engine import FaceEngine
from face_engine.evaluation import EventIndex, Labels, selfies

MIN_PEOPLE, MIN_PHOTOS = 10, 300


def collect(engine: FaceEngine, data: Path) -> tuple[np.ndarray, np.ndarray, int, dict[str, int]]:
    """Scores en labels van alle (selfie, foto)-paren; plus aantal positieven en statistieken."""
    labels = Labels.read(data / "labels.csv")
    index = EventIndex.build(engine, data / "event")
    photos = set(index.photos)
    scores: list[float] = []
    positive: list[bool] = []
    n_pos = 0
    stats = {"people": 0, "selfies": 0, "selfies_rejected": 0}
    for person, truth in labels.by_person.items():
        truth = truth & photos
        paths = selfies(data / "people", person)
        if not paths:
            continue
        stats["people"] += 1
        for p in paths:
            check = engine.check_selfie(p.read_bytes())
            stats["selfies"] += 1
            n_pos += len(truth)  # ook positieven zonder gedetecteerd gezicht tellen mee voor recall
            if not check.ok or check.embedding is None:
                stats["selfies_rejected"] += 1
                continue
            for name, s in index.best_scores(check.embedding).items():
                scores.append(s)
                positive.append(name in truth)
    stats["photos"] = len(index.photos)
    stats["faces"] = len(index.names)
    return np.array(scores), np.array(positive, dtype=bool), n_pos, stats


def sweep(scores: np.ndarray, pos: np.ndarray, n_pos: int, grid: np.ndarray) -> list[dict[str, float]]:
    rows = []
    for t in grid:
        sel = scores >= t
        tp = int((sel & pos).sum())
        fp = int((sel & ~pos).sum())
        rows.append(
            {
                "t": float(t),
                "precision": tp / (tp + fp) if tp + fp else 1.0,
                "recall": tp / n_pos if n_pos else 0.0,
                "tp": tp,
                "fp": fp,
            }
        )
    return rows


def band_precision(scores: np.ndarray, pos: np.ndarray, lo: float, hi: float) -> float:
    sel = (scores >= lo) & (scores < hi)
    return float(pos[sel].mean()) if sel.any() else 1.0


def choose(
    scores: np.ndarray, pos: np.ndarray, rows: list[dict[str, float]], target_high: float, target_med: float
) -> tuple[float | None, float | None]:
    t_high = None
    for i, r in enumerate(rows):
        if all(x["precision"] >= target_high for x in rows[i:]):
            t_high = r["t"]
            break
    if t_high is None:
        return None, None
    t_low = t_high
    for r in rows:
        if r["t"] < t_high and band_precision(scores, pos, r["t"], t_high) >= target_med:
            t_low = r["t"]
            break
    return t_high, t_low


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path(os.environ.get("FACE_EVAL_DATA", "~/rubio-evaldata")))
    ap.add_argument("--out", type=Path, default=Path("kalibratie.md"))
    ap.add_argument("--model", default="buffalo_l")
    ap.add_argument("--target-high", type=float, default=0.97)
    ap.add_argument("--target-medium", type=float, default=0.70)
    args = ap.parse_args()
    data = args.data.expanduser()
    if not (data / "labels.csv").exists():
        print(f"geen labels.csv in {data}", file=sys.stderr)
        return 2

    engine = FaceEngine.load(model=args.model)
    t0 = time.perf_counter()
    scores, pos, n_pos, stats = collect(engine, data)
    grid = np.round(np.arange(0.20, 0.801, 0.01), 2)
    rows = sweep(scores, pos, n_pos, grid)
    t_high, t_low = choose(scores, pos, rows, args.target_high, args.target_medium)

    warn = []
    if stats["people"] < MIN_PEOPLE or stats["photos"] < MIN_PHOTOS:
        warn.append(
            f"> ⚠️ Testset te klein voor de Definition of Done (≥ {MIN_PEOPLE} personen, ≥ {MIN_PHOTOS} "
            f"foto's): {stats['people']} personen, {stats['photos']} foto's."
        )
    if t_high is None:
        warn.append(f"> ⚠️ Geen drempel haalt precision ≥ {args.target_high}. Model of testset nakijken.")

    lines = [
        f"# Kalibratie face-engine — {date.today().isoformat()}",
        "",
        f"Model `{args.model}` · {stats['people']} personen · {stats['selfies']} selfies "
        f"({stats['selfies_rejected']} afgekeurd) · {stats['photos']} eventfoto's · "
        f"{stats['faces']} gezichten · "
        f"{int(pos.sum())}/{n_pos} positieve paren met een score · {time.perf_counter() - t0:.0f} s",
        "",
        *warn,
        "",
        "## Voorstel",
        "",
    ]
    if t_high is not None and t_low is not None:
        hi = next(r for r in rows if r["t"] == t_high)
        lo = next(r for r in rows if r["t"] == t_low)
        lines += [
            "```",
            f"MATCH_T_HIGH={t_high:.2f}",
            f"MATCH_T_LOW={t_low:.2f}",
            "```",
            "",
            f"- high (≥ {t_high:.2f}): precision {hi['precision']:.3f}, recall {hi['recall']:.3f}",
            f"- medium ({t_low:.2f}–{t_high:.2f}): precision "
            f"{band_precision(scores, pos, t_low, t_high):.3f}",
            f"- high + medium (≥ {t_low:.2f}): recall {lo['recall']:.3f}",
            "",
            "Zet deze waarden in `.env` / `.env.example` en draai daarna "
            "`uv run python evals/run_evals.py --priority must`.",
        ]
    else:
        lines.append("Geen voorstel (zie waarschuwing).")
    lines += [
        "",
        "## Precision / recall per drempel (score ≥ t)",
        "",
        "| t | precision | recall | TP | FP |",
        "|---|---|---|---|---|",
        *(
            f"| {r['t']:.2f} | {r['precision']:.3f} | {r['recall']:.3f} | {r['tp']} | {r['fp']} |"
            for r in rows
        ),
        "",
        "_Precision en recall zijn hier over alle paren samen berekend (micro); "
        "de evals middelen per persoon._",
        "",
    ]
    args.out.write_text("\n".join(lines))
    print(f"rapport geschreven naar {args.out}")
    if t_high is not None:
        print(f"MATCH_T_HIGH={t_high:.2f}\nMATCH_T_LOW={t_low:.2f}")
    return 0 if t_high is not None else 1


if __name__ == "__main__":
    sys.exit(main())
