# Claude Code — worker

Lees `DESIGN.md`, `SCOPE.md` en `../docs/01-Datamodel.md` (sectie Opkuis).

Regels:
- Geen eigen kopie van DB-modellen: importeer uit `rubio_api.models` en hergebruik `rubio_api.services`.
- Elke taak idempotent en één foto per taak.
- Tests met Celery `task_always_eager=True` + test-DB + fake face-engine.
- Na elke wijziging: `uv run pytest` en `uv run pytest evals/ -m must`.
