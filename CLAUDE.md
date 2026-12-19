# Claude Code — rubio-backend

## Repo-indeling (één uv-workspace)
- Root = de API (`src/rubio_api`, `alembic/`). Deze file geldt voor de hele repo; de regels hieronder gaan over de API.
- `face-engine/`, `worker/` en `infra/` hebben elk een eigen `CLAUDE.md` met extra regels. Werk je in zo'n map, volg die dan ook (bij conflict wint de file in de map).
- `docs/` = gedeelde specs (ook de Obsidian-vault van Arno, via symlink). Wijzig ze enkel als de taak dat vraagt.
- Installeren: `uv sync --all-packages`. Dependency toevoegen: `uv add --package <rubio-api|rubio-face-engine|rubio-worker> <pakket>`.
- Lint: `uv run ruff check . && uv run ruff format --check .` (config in de root-`pyproject.toml`).

## API

Lees `DESIGN.md`, `SCOPE.md` en de relevante delen van `docs/02-API-spec.md`, `docs/01-Datamodel.md` en `docs/03-Taken-per-stap.md` voor je begint.

Regels:
- Routers dun, logica in `services/`, services gooien `DomainError(code, message, status)`.
- SQLAlchemy is sync → endpoints als `def`, niet `async def`.
- Elke modelwijziging = Alembic-migratie (autogenerate, daarna nalezen), upgrade én downgrade testen.
- Selfie-bytes en embeddings nooit opslaan of loggen. Geen request-body logging op `/public/*/search`.
- Foutcodes exact zoals in de API-spec (`NO_FACE_FOUND`, `CONSENT_REQUIRED`, …).
- Na elke taak: `uv run pytest` en `uv run pytest evals/ -m must`; rapporteer per eval-id.
- `face-engine` gebruik je als dependency; in tests vervang je het door een fake met vaste embeddings.
