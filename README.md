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

## Afhankelijkheden

```
rubio-web ──► rubio-api (HTTP, /api/v1) ─► Postgres + pgvector
                 │  ▲
                 │  └── face-engine (search, in-process)
                 └─► Redis queue ─► worker ─► face-engine (detect/embed)
                                      └──► object storage (MinIO/S3)
```

- `face-engine` hangt van niets af. De API en `worker` gebruiken hem als lokale dependency
  (`uv add --editable ./face-engine` vanuit de root, `../face-engine` vanuit `worker/`).
- `worker` gebruikt de modellen en services van de API (zelfde database), geen eigen kopie.

## Bouwvolgorde

1. `face-engine` (kalibratie-eval groen) → 2. API stap 1 (upload + search synchroon) → 3. `worker` + auth →
4. visitor-web → 5. dashboard-web → 6. `infra` productie → 7. mobile-app.

## Werken met Claude Code

Open Claude Code in de map van één onderdeel. Het leest daar `CLAUDE.md`, die verwijst naar `DESIGN.md`,
`SCOPE.md` en `evals/`. Evals zijn vaste scenario's die het gedrag van het systeem vastleggen (kwaliteit,
privacy, contract, snelheid); een eval met prioriteit `must` die faalt, blokkeert een release.
