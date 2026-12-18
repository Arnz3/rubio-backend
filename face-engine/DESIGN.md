# face-engine — DESIGN

> Pure Python-library die gezichten vindt en vergelijkt. Geen HTTP, geen database, geen opslag. Wordt in-process gebruikt door `rubio-backend` (search) en `worker` (verwerking). Zo blijft de gevoeligste logica op één plek en goed testbaar.

## Verantwoordelijkheden

1. **Detecteren**: gezichten in een afbeelding vinden (bbox, detectiescore, landmarks).
2. **Embedden**: per gezicht een L2-genormaliseerde vector van 512 dimensies.
3. **Kwaliteit beoordelen**: is een selfie bruikbaar? (precies 1 gezicht, groot genoeg, scherp genoeg)
4. **Scoren**: cosine similarity → `confidence` (`high` / `medium` / `none`) op basis van drempels.
5. **Kalibreren**: drempels bepalen op een gelabelde testset (script + rapport).

## Publieke interface (voorstel)

```python
# face_engine/__init__.py
from face_engine.types import Face, SelfieCheck, Confidence
from face_engine.engine import FaceEngine

engine = FaceEngine.load(model="buffalo_l", providers=["CPUExecutionProvider"])

faces: list[Face] = engine.detect(image_bytes)  # alle gezichten met det_score >= min_det_score
check: SelfieCheck = engine.check_selfie(
    image_bytes
)  # ok | NO_FACE_FOUND | MULTIPLE_FACES | FACE_TOO_SMALL | IMAGE_UNREADABLE
emb = check.embedding  # alleen als ok; numpy float32 (512,)
conf: Confidence = engine.confidence(score=0.61)  # "high" | "medium" | "none"
```

```python
@dataclass(frozen=True)
class Face:
    bbox: tuple[int, int, int, int]  # x, y, w, h in pixels van het origineel (na EXIF-rotatie)
    det_score: float
    embedding: np.ndarray  # float32, shape (512,), norm ≈ 1.0
```

## Belangrijke keuzes

| Keuze | Waarom |
|---|---|
| EXIF-rotatie corrigeren vóór detectie | telefoonfoto's staan anders gedraaid → gemiste gezichten en verkeerde bbox |
| Afbeelding verkleinen tot max 1920 px lange zijde voor detectie, bbox terugschalen | snelheid; gezichten op eventfoto's zijn zelden kleiner dan 40 px na verkleinen |
| Embeddings normaliseren | dan is cosine similarity = dot product, en pgvector `<=>` werkt consistent |
| Model 1× laden per proces (`FaceEngine.load`) | laden duurt seconden en ~300 MB RAM |
| Drempels uit config (`MATCH_T_HIGH`, `MATCH_T_LOW`, `FACE_MIN_DET_SCORE`, `SELFIE_MIN_FACE_PX`) | kalibratie verandert ze zonder code te wijzigen |
| Geen logging van afbeeldingen of vectoren | privacy; enkel tellingen en tijden loggen |
| Eigen dunne ONNX-laag (SCRFD + ArcFace) i.p.v. het `insightface`-pakket | geen C-extensie om te bouwen, attribuutmodellen worden nooit geladen, ander model inpluggen = nieuwe `Detector`/`Embedder` |
| Aparte detectiedrempel voor eventfoto's (`FACE_MIN_DET_SCORE`, 0.5) en selfies (`SELFIE_MIN_DET_SCORE`, 0.7) | eventfoto's: geen gezichten missen; selfie: strenger, zoals de API-spec vraagt |
| Selfies detecteren op max 640 px, eventfoto's op max 1920 px | selfie-gezichten zijn groot; p95 ~200 ms i.p.v. ~500 ms |

## Selfie-check (volgorde)

1. Decoderen lukt niet → `IMAGE_UNREADABLE`
2. 0 gezichten met `det_score ≥ 0.7` → `NO_FACE_FOUND`
3. Meer dan 1 gezicht → `MULTIPLE_FACES` (uitzondering: tweede gezicht < 30% van de grootte van het grootste → negeren; mensen op de achtergrond)
4. Gezicht kleiner dan `SELFIE_MIN_FACE_PX` (112) → `FACE_TOO_SMALL`
5. Anders `ok` + embedding

## Licentie (blokkerend vóór livegang)

De voorgetrainde InsightFace-modellen (`buffalo_l`) zijn standaard enkel voor niet-commercieel gebruik. Houd de interface model-onafhankelijk (`FaceEngine.load(model=...)`) zodat een ander of commercieel gelicentieerd model kan worden ingeplugd. De evals in `evals/` moeten dan opnieuw draaien met hetzelfde slaagcriterium.

## Structuur

```
face-engine/
  pyproject.toml          # naam: rubio-face-engine, package: face_engine
  src/face_engine/
    __init__.py  engine.py  types.py  quality.py  imageio.py  config.py
  scripts/calibrate.py    # gelabelde set → precision/recall per drempel → kalibratie.md
  tests/                  # unit tests met 3 vaste testfoto's
  evals/
```
