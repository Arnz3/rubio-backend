# Rubio — backend

> Organisatoren uploaden eventfoto's; bezoekers scannen een selfie en vinden de foto's waar ze op staan.

Deze repo bevat alles wat in Python draait, plus infra en de gedeelde docs. De frontends (visitor-web,
dashboard-web, mobile-app) staan in de aparte repo [`rubio-web`](https://github.com/Arnz3/rubio-web).

## Mappen

| Map | Wat | Stack | Stap |
|---|---|---|---|
| `/` (root: `src/rubio_api`, `alembic/`) | API: organisator-CRUD, upload, auth, publieke bezoekers-API, search | FastAPI · Postgres/pgvector | 1–2 |
| `face-engine/` | Gezichtsdetectie, embeddings, matching, kalibratie. Pure library, geen HTTP | Python · ONNX | 1 |
| `worker/` | Achtergrondverwerking: foto → thumbnail + gezichten, opkuis bewaartermijn | Celery/Redis | 2 |
| `infra/` | Docker Compose, EU-hosting, HTTPS, backups, monitoring | Docker · Caddy/Traefik | 2–4 |
| `docs/` | Datamodel, API-spec, taken per stap, dev-setup, UI-flows, beslissingen | Markdown (Obsidian) | — |

Elke onderdeelmap (en de root voor de API) heeft `DESIGN.md`, `SCOPE.md`, `CLAUDE.md` en `evals/`.

## Opzetten (één uv-workspace)

De repo is één [uv-workspace](https://docs.astral.sh/uv/concepts/projects/workspaces/): de API (root),
`face-engine/` en `worker/` delen één `uv.lock` en één `.venv`. Ruff- en pytest-config staan in de root-`pyproject.toml`.

```bash
cp .env.example .env
docker compose up -d        # Postgres 16 met pgvector
uv sync --all-packages      # alles installeren (zonder --all-packages enkel de API + face-engine)
uv run pre-commit install   # ruff check + format bij elke commit
uv run alembic upgrade head
uv run pytest               # tests van API, face-engine en worker
uv run ruff check . && uv run ruff format --check .   # lint
```

De API-tests draaien tegen een aparte database (`<POSTGRES_DB>_test`, of `TEST_POSTGRES_DB`) die vanzelf
wordt aangemaakt en gemigreerd; elke test rolt zijn transactie terug. De fixtures staan in de root-`conftest.py`.
GitHub Actions (`.github/workflows/ci.yml`) draait bij elke PR lint, migraties (upgrade/downgrade) en tests.

Een dependency toevoegen aan één onderdeel: `uv add --package rubio-face-engine <pakket>` (of `rubio-worker`);
zonder `--package` gaat ze naar de API.

## Afhankelijkheden

```
rubio-web ──► rubio-api (HTTP, /api/v1) ─► Postgres + pgvector
                 │  ▲
                 │  └── face-engine (search, in-process)
                 └─► Redis queue ─► worker ─► face-engine (detect/embed)
                                      └──► object storage (MinIO/S3)
```

- `face-engine` hangt van niets af. De API en `worker` gebruiken hem als workspace-dependency
  (`rubio-face-engine = { workspace = true }` in `[tool.uv.sources]`).
- `worker` gebruikt de modellen en services van de API (zelfde database), geen eigen kopie.

## Bouwvolgorde

1. `face-engine` (kalibratie-eval groen) → 2. API stap 1 (upload + search synchroon) → 3. `worker` + auth →
4. visitor-web → 5. dashboard-web → 6. `infra` productie → 7. mobile-app.

## Werken met Claude Code

Open Claude Code in de map van één onderdeel. Het leest daar `CLAUDE.md`, die verwijst naar `DESIGN.md`,
`SCOPE.md` en `evals/`. Evals zijn vaste scenario's die het gedrag van het systeem vastleggen (kwaliteit,
privacy, contract, snelheid); een eval met prioriteit `must` die faalt, blokkeert een release.
