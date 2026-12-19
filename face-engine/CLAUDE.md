# Claude Code — face-engine

Lees eerst `DESIGN.md` en `SCOPE.md` in deze map, en `../docs/02-API-spec.md` (sectie Zoeken) voor de foutcodes.

Regels:
- Dit is een library: geen FastAPI, geen database, geen netwerk (behalve eenmalige modeldownload).
- Log nooit afbeeldingen, embeddings of bestandsnamen van selfies.
- Python 3.12, `uv`, `ruff`, `pytest`. Type hints overal.
- Na elke wijziging: `uv run pytest face-engine/tests` (vanuit de repo-root) en, in deze map, `uv run python evals/run_evals.py --priority must`. Rapporteer de resultaten per eval-id.
- Testdata met echte gezichten staat buiten de repo (`FACE_EVAL_DATA`), nooit committen.
