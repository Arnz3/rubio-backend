---
tags: [projecten, rubio-bv, docs, dev]
created: 2026-12-17
related: "[[README]] [[03-Taken-per-stap]]"
---

# 04 — Dev-setup en conventies

## Lokaal opzetten

```bash
git clone git@github.com:Arnz3/rubio-backend.git && cd rubio-backend
cp .env.example .env            # nog aan te maken, zie hieronder
docker compose up -d postgres   # (later ook: minio, redis)
uv sync --all-packages          # één uv-workspace: API + face-engine + worker
uv run alembic upgrade head
uv run fastapi dev src/rubio_api/main.py   # → http://localhost:8000/api/docs
uv run pytest
```

### `.env.example` (voorstel, toevoegen aan repo)
```dotenv
POSTGRES_USER=rubio
POSTGRES_PASSWORD=rubio
POSTGRES_DB=rubio
DATABASE_HOST=localhost
DATABASE_PORT=5432

STORAGE_BACKEND=local
STORAGE_LOCAL_DIR=./data/storage
# STORAGE_BACKEND=s3
# S3_ENDPOINT=http://localhost:9000
# S3_BUCKET=rubio
# S3_ACCESS_KEY=rubio
# S3_SECRET_KEY=rubiorubio

FACE_MODEL=buffalo_l
FACE_MIN_DET_SCORE=0.6
MATCH_T_HIGH=0.55     # voorlopig — overschrijven na kalibratie
MATCH_T_LOW=0.42

JWT_SECRET=change-me
JWT_EXPIRE_MINUTES=60
REDIS_URL=redis://localhost:6379/0
```
`.env` en `data/` in `.gitignore`.

### docker-compose — doelbeeld na stap 2
```yaml
services:
  postgres: { image: pgvector/pgvector:pg16, ... }   # i.p.v. postgres:16
  minio:
    image: minio/minio
    command: server /data --console-address ":9001"
    ports: ["9000:9000", "9001:9001"]
    environment: { MINIO_ROOT_USER: rubio, MINIO_ROOT_PASSWORD: rubiorubio }
  redis: { image: redis:7, ports: ["6379:6379"] }
  api:    { build: ., command: uvicorn rubio_api.main:app --host 0.0.0.0, depends_on: [postgres, redis, minio] }
  worker: { build: ., command: celery -A rubio_api.worker worker -c 2, depends_on: [postgres, redis, minio] }
```

### InsightFace-dependencies
`uv add insightface onnxruntime opencv-python-headless pillow pgvector numpy`
- Op Mac (Apple Silicon) `onnxruntime` gebruikt CPU; prima voor dev.
- Modellen (~300 MB) worden bij eerste gebruik gedownload naar `~/.insightface`. In Docker: in de image bakken of als volume mounten, zodat de worker niet bij elke start downloadt.
- Let op de licentie van de voorgetrainde InsightFace-modellen (o.a. `buffalo_l`): die zijn standaard voor **niet-commercieel** onderzoek. Vóór livegang nagaan of je een commerciële licentie nodig hebt of een ander model moet gebruiken. Zie ook [[06-Beslissingen]].

## Projectstructuur (huidige + uitbreiding)

```
src/rubio_api/
  main.py              app factory, lifespan (model laden)
  config.py            Settings
  database.py          engine, Base, get_session
  core/
    security.py        hashing (+ JWT in stap 2)
    deps.py            current_user, require_org_owner, visitor_session   ← nieuw
    errors.py          DomainError(code, message, status) + handler        ← nieuw
  models/              1 bestand per tabel
  api/v1/
    routers/           dun: valideren, deps, service aanroepen, HTTP-fouten
    routers/public.py  alles onder /public                                 ← nieuw
    schemas/           Pydantic in/out
  services/            businesslogica, geen FastAPI-imports
    storage.py, faces.py, processing.py, search.py                        ← nieuw
  worker.py            Celery app + taken (stap 2)                         ← nieuw
scripts/calibrate.py                                                       ← nieuw
tests/
  conftest.py          db-fixture (transactie per test), client, factories
  fixtures/faces/      testfoto's (eigen foto's of toestemming!)
```

## Conventies

- **Router = dun, service = logica.** Services krijgen een `Session` mee en gooien `DomainError`, geen `HTTPException`. Zo kan de worker dezelfde services gebruiken.
- **Sync of async:** SQLAlchemy is nu sync → endpoints als `def` (niet `async def`). Alleen `async def` als je echt `await` gebruikt.
- **Naamgeving:** code in het Engels (`Picture`, `event_id`), documentatie en UI-teksten in het Nederlands.
- **Migraties:** altijd via `alembic revision --autogenerate -m "korte beschrijving"`, daarna handmatig nalezen (autogenerate mist o.a. extensies en enums correct).
- **Tijd:** altijd `datetime.now(UTC)`, kolommen `DateTime(timezone=True)`.
- **ID's naar buiten:** organisator-API mag int-id's gebruiken; publieke API alleen `slug`, `search_id` (uuid) en `picture_id` mét `search_id`-controle.
- **Logging:** `logging` met JSON-formatter in productie. Nooit request bodies loggen van `/public/*/search`.
- **Git:** `main` altijd groen. Branches `feat/…`, `fix/…`, `chore/…` (je gebruikt nu `mod/…` — prima, maar kies één). Squash-merge.
- **Commits:** kort, gebiedende wijs: `add picture upload endpoint`.

## Testen

| Soort | Wat | Hoe |
|---|---|---|
| Unit | services (storage, faces met 3 vaste testfoto's, search-ranking) | pytest, geen DB waar het kan |
| API | elke route: happy path + 404 + autorisatie | `TestClient` + test-DB |
| Kwaliteit | matching-precisie/recall | `scripts/calibrate.py` op gelabelde set, niet in CI (te traag) |
| E2E (stap 3) | bezoekersflow op mobiel viewport | Playwright |

Face-model in API-tests mocken met een fake `FaceService` die vaste embeddings teruggeeft → tests blijven snel.

## Handige commando's

```bash
uv run alembic revision --autogenerate -m "add faces"
uv run alembic upgrade head / downgrade -1
uv run ruff check --fix && uv run ruff format
docker compose exec postgres psql -U rubio -c "select event_id, count(*) from faces group by 1"
```
