# rubio-backend — SCOPE

## In scope
- Stap 0: opkuis bestaande CRUD (zie DESIGN.md)
- Stap 1: storage-abstractie (local/S3), upload-endpoint, migraties (events/pictures/faces), verwerking (synchroon), search-endpoint
- Stap 2: JWT-auth + autorisatie per organisatie, consent + visitor sessions, Redis-cache van resultaten, rate limiting, publish/close, processing-tellers, opkuis-taken (aangestuurd door worker)
- Stap 3: endpoints die de frontends nodig hebben: QR (png/pdf), zip-download, verwijderverzoeken, statistieken per event

## Buiten scope
- Gezichtsherkenning zelf (→ `face-engine`)
- Zware verwerking in de request vanaf stap 2 (→ `worker`)
- Betalingen, facturatie, meerdere gebruikers per organisatie (later)
- Zoeken over events heen — nooit

## Klaar als
- Taken 0.x, 1.x en 2.x uit `docs/03-Taken-per-stap.md` afgevinkt volgens hun "klaar als"
- Alle `must`-evals in `evals/cases.yaml` slagen
- `uv run pytest` groen, `ruff` schoon, OpenAPI op `/api/docs` toont summary + response model per route
