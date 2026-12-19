# rubio-face-engine

Pure Python-library die gezichten vindt en vergelijkt voor Rubio. Geen HTTP, geen database, geen opslag.
Wordt in-process gebruikt door `rubio-backend` (search) en `worker` (verwerking). Zie `DESIGN.md` en `SCOPE.md`.

## Installeren

Lid van de uv-workspace in de root van de repo (één `uv.lock`, één `.venv`):

```bash
uv sync --all-packages                 # in de repo-root
uv run pytest face-engine/tests        # unit tests (downloadt het model bij de eerste run, ~280 MB)
```

Andere onderdelen gebruiken hem via `rubio-face-engine = { workspace = true }`. Een dependency toevoegen:
`uv add --package rubio-face-engine <pakket>`.

Het model wordt gezocht in `$FACE_MODEL_DIR/<model>/` (standaard `~/.insightface/models/buffalo_l/`, dezelfde
map als het `insightface`-pakket, dus een bestaande PoC-download wordt hergebruikt). Ontbreekt het, dan
wordt het eenmalig gedownload. Enkel `det_10g.onnx` (detectie) en `w600k_r50.onnx` (herkenning) worden
geladen; de attribuutmodellen (leeftijd/geslacht) uit hetzelfde pakket nooit.

## Gebruik

```python
from face_engine import FaceEngine

engine = FaceEngine.load(model="buffalo_l", providers=["CPUExecutionProvider"])  # 1x per proces

faces = engine.detect(image_bytes)  # list[Face]: bbox (x, y, w, h), det_score, embedding (512,)
check = engine.check_selfie(selfie_bytes)  # check.ok / check.code / check.embedding
if check.ok:
    score = engine.similarity(check.embedding, faces[0].embedding)  # cosine = dot product
    engine.confidence(score)  # "high" | "medium" | "none"
```

`detect` gooit `ImageUnreadableError` bij kapotte data; `check_selfie` geeft dan `IMAGE_UNREADABLE` terug.
Foutcodes van `check_selfie`: `NO_FACE_FOUND`, `MULTIPLE_FACES`, `FACE_TOO_SMALL`, `IMAGE_UNREADABLE`
(zelfde als `POST /public/events/{slug}/search` in `docs/02-API-spec.md`).

## Configuratie

Alle drempels komen uit omgevingsvariabelen, zie `.env.example`. `MATCH_T_HIGH`/`MATCH_T_LOW` zijn
startwaarden tot de kalibratie gedraaid is.

## Evals en kalibratie

```bash
FACE_EVAL_DATA=~/rubio-evaldata uv run python evals/run_evals.py --priority must
FACE_EVAL_DATA=~/rubio-evaldata uv run python scripts/calibrate.py   # schrijft kalibratie.md
uv run python evals/run_evals.py --synthetic   # rooktest zonder echte data (geen kwaliteitsevals)
```

Structuur van `FACE_EVAL_DATA`: zie `evals/README.md`. Echte gezichten nooit committen.

## Andere modellen

`FaceEngine(detector, embedder, settings)` accepteert elke `Detector`/`Embedder` (zie `models.py`).
Een nieuw ONNX-model met dezelfde vorm als buffalo_l toevoegen = één regel in `MODELS`. Draai daarna de
kalibratie en evals opnieuw.
