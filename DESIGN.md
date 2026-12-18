# rubio-backend (API) — DESIGN

> FastAPI-app onder `/api/v1`. Twee doelgroepen: **organisatoren** (JWT) en **bezoekers** (anoniem, onder `/public`). Volledige endpoint-lijst en JSON-vormen: `docs/02-API-spec.md`. Datamodel: `docs/01-Datamodel.md`.

## Lagen

```
routers/   dun: input valideren, dependencies (auth, sessie), service aanroepen, DomainError → HTTP
services/  businesslogica, krijgen een Session mee, geen FastAPI-imports (worker hergebruikt ze)
models/    SQLAlchemy 2.0, 1 bestand per tabel
core/      config, security (bcrypt, JWT), deps, errors
```

## Belangrijkste flows

**Upload (stap 1 synchroon, stap 2 via queue)**
`POST /album/{id}/pictures` → per bestand: type checken op inhoud (Pillow), sha256, dubbel? → `skipped` · anders storage `put` + rij `status=uploaded` → stap 1: `process_picture()` direct; stap 2: `process_picture.delay(id)`.

**Search (bezoeker)**
`POST /public/events/{slug}/search` → sessie + actieve consent? anders 403 → `face_engine.check_selfie(bytes)` → foutcode? 422 → query op `faces` met `event_id`-filter, beste score per foto, verborgen foto's eruit → `confidence` per foto → (stap 2) resultaat in Redis onder `search_id` (TTL 1 u) → response. Bytes en embedding verlaten de functie niet.

**Publiceren**
`POST /event/{id}/publish` → checks (≥1 verwerkte foto, `delete_after`, `consent_version`) → `status=published`, anders 400 met lijst wat ontbreekt.

## Beveiliging en privacy
- Organisator ziet enkel eigen organisaties; vreemde id's → **404** (niet 403).
- Publieke API kent alleen `slug`, `search_id`, en `picture_id` in combinatie met een geldige `search_id`.
- Rate limit op `/public/*` (stap 2): 10 searches / 10 min per IP.
- Middleware en Sentry loggen **geen request bodies** voor `/public/*/search`.
- Signed URL's voor beelden (1 u geldig), nooit publieke bucket.

## Bestaande code — eerst opkuisen (stap 0)
`async def` endpoints met een sync Session → `def`; `GET /album/{id}` geeft 500 bij onbestaand → 404; `PictureRead.thumb_url` optioneel; `ondelete=CASCADE` op albums/pictures; Postgres-image → `pgvector/pgvector:pg16`.

## Configuratie
Zie tabel "Configuratie (env)" in `docs/02-API-spec.md`. Nieuwe variabelen altijd ook in `.env.example`.
