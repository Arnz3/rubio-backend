---
tags: [projecten, rubio-bv, docs, api]
created: 2026-12-17
related: "[[README]] [[01-Datamodel]] [[Backend]]"
---

# 02 — API-spec

> Basis-URL: `/api/v1` (zoals nu in `main.py`). FastAPI genereert de echte OpenAPI op `/api/docs`; dit document is het **contract** dat je vooraf afspreekt, zodat frontend en backend tegelijk kunnen. Twee doelgroepen, twee "zones":
>
> - **Organisator-API** — vereist `Authorization: Bearer <jwt>` (vanaf stap 2; in stap 1 nog open).
> - **Publieke bezoekers-API** onder `/api/v1/public/...` — geen account, wel een anonieme `visitor_session` + toestemming.

## Algemene afspraken

| Onderwerp | Afspraak |
|---|---|
| Formaat | JSON, `snake_case`, datums ISO 8601 met tijdzone (UTC opslaan) |
| Lijsten | `?limit=50&offset=0` → `{ "items": [...], "total": 123 }` |
| Fouten | FastAPI-standaard `{"detail": "..."}`; voor domeinfouten `{"detail": {"code": "NO_FACE_FOUND", "message": "..."}}` zodat de UI op `code` kan reageren |
| Statuscodes | 201 create, 204 delete, 400 ongeldige input, 401 geen/ongeldige token, 403 geen rechten of geen consent, 404, 409 conflict (dubbel), 413 te groot, 422 validatie, 429 rate limit |
| Autorisatie | Organisator ziet alleen data van organisaties waarvan hij `owner` is. Fout = **404** (niet 403), zodat je niet kan raden welke id's bestaan |
| PUT vs PATCH | Huidige code gebruikt `PUT` met optionele velden = eigenlijk PATCH. Voorstel: hernoemen naar `PATCH` bij de auth-refactor in stap 2 |

---

## Auth (stap 2)

| Methode + route | Body | Response |
|---|---|---|
| `POST /auth/register` | `email, password, name` | 201 `UserRead` |
| `POST /auth/login` | form `username, password` (OAuth2PasswordRequestForm → werkt meteen in Swagger "Authorize") | `{access_token, token_type:"bearer", expires_in}` |
| `GET /auth/me` | — | `UserRead` + `organizations[]` |

JWT: HS256, `sub=user_id`, 60 min geldig. Refresh-token pas als het dashboard dagelijks gebruikt wordt (niet nodig voor MVP).

## Organisaties & events (bestaat grotendeels)

| Methode + route | Opmerking |
|---|---|
| `GET /organization/` · `POST` · `GET/PUT/DELETE /organization/{id}` | bestaat |
| `GET /organization/{id}/events` | **nieuw** — lijst voor het dashboard, met tellers (zie `EventSummary`) |
| `POST /event/` | bestaat; genereert nu ook `slug`, `status=draft` |
| `GET /event/{id}` | + `stats` (zie hieronder) |
| `POST /event/{id}/publish` | **nieuw** — controleert: ≥1 verwerkte foto, `delete_after` gezet, `consent_version` gezet → `status=published`. Anders 400 met lijst van wat ontbreekt |
| `POST /event/{id}/close` | **nieuw** — zoeken dicht |
| `GET /event/{id}/qr.png?size=1024` en `qr.pdf` | **nieuw (stap 3)** — QR naar `https://<domein>/e/{slug}`; PDF = A4-affiche |

```jsonc
// EventSummary / EventRead.stats
{
  "id": 12, "name": "Zomerbar 2027", "slug": "zomerbar-2027-k7f3q", "status": "published",
  "start": "2027-07-03T18:00:00Z", "end": "2027-07-04T02:00:00Z",
  "delete_after": "2027-10-04T00:00:00Z", "search_open_until": "2027-08-04T00:00:00Z",
  "stats": {
    "pictures_total": 1840, "pictures_processing": 120, "pictures_failed": 3,
    "faces_total": 6210, "searches": 412, "downloads": 1033, "removal_requests_open": 1
  }
}
```

## Albums

| Methode + route | Opmerking |
|---|---|
| bestaand `GET/POST /album/`, `GET/PUT/DELETE /album/{id}` | `GET /album/{id}` moet 404 geven bij `None` (nu 500) |
| `GET /event/{id}/albums` | **nieuw** — albums van één event met `picture_count` |

## Foto's (pictures)

### Upload — `POST /album/{album_id}/pictures` (stap 1)
- `multipart/form-data`, veld `files` (meerdere). Max **25 MB per bestand**, max **50 bestanden per request** (de UI stuurt in batches).
- Toegelaten: `image/jpeg`, `image/png`, `image/heic`→ later. Controle op **inhoud** (Pillow open), niet enkel extensie.
- Per bestand: sha256 → bestaat al in event? → `skipped`. Anders opslaan in storage, rij aanmaken met `status=uploaded`.
- Stap 1: daarna synchroon verwerken (gezichten + thumbnail). Stap 2: taak op de queue, response meteen terug.

```jsonc
// 207-achtig, altijd 200 met per-bestand resultaat
{
  "accepted": [{ "id": 901, "original_filename": "IMG_0012.jpg", "status": "uploaded" }],
  "skipped":  [{ "original_filename": "IMG_0013.jpg", "reason": "DUPLICATE" }],
  "rejected": [{ "original_filename": "notes.pdf", "reason": "UNSUPPORTED_TYPE" }]
}
```

> Later (als uploads via de API te traag worden): **presigned upload** — `POST /album/{id}/uploads` geeft per bestand een presigned PUT-URL naar S3/MinIO, client uploadt rechtstreeks, daarna `POST /album/{id}/uploads/complete`. Niet nodig voor MVP.

### Overige
| Methode + route | Opmerking |
|---|---|
| `GET /album/{id}/pictures?status=&limit=&offset=` | lijst met `thumb_url` (signed, 1 u geldig) |
| `GET /picture/{id}` | metadata + `full_url` (signed) + `faces[]` (bbox, det_score — **geen embedding**) |
| `PATCH /picture/{id}` | `hidden`, `album_id` |
| `DELETE /picture/{id}` | verwijdert storage-objecten + faces (cascade) |
| `POST /picture/{id}/reprocess` | bij `failed` |
| `GET /event/{id}/processing` | `{uploaded, processing, done, failed}` — dashboard pollt dit elke 3 s tijdens upload |

```jsonc
// PictureRead
{
  "id": 901, "album_id": 4, "status": "done", "face_count": 3, "hidden": false,
  "width": 6000, "height": 4000, "taken_at": "2027-07-03T21:14:09Z",
  "thumb_url": "https://…signed…", "full_url": "https://…signed…"   // full_url enkel in detail
}
```

---

## Publieke bezoekers-API (`/public`)

Geen JWT. Rate limit per IP (stap 2): bv. **10 searches / 10 min**, 60 overige requests / min.

### 1. Event ophalen — `GET /public/events/{slug}`
```jsonc
{
  "name": "Zomerbar 2027", "organizer_name": "Jeugdhuis X", "date": "2027-07-03",
  "cover_thumb_url": "https://…", "status": "published",   // of "closed" → UI toont "zoeken is gesloten"
  "pictures_total": 1840,
  "consent": { "version": "2027-01", "text_md": "…", "privacy_url": "https://…" },
  "search_open_until": "2027-08-04T00:00:00Z"
}
```
404 als het event niet bestaat of `draft` is.

### 2. Toestemming geven — `POST /public/events/{slug}/consent`
Body `{ "consent_version": "2027-01", "granted": true }`
→ maakt `visitor_session` + `consent`; zet httpOnly cookie `rubio_vs` (SameSite=Lax, Secure) **en** geeft `{ "session_token": "…", "expires_at": "…" }` terug (voor de latere Flutter-app).
409 als `consent_version` niet de actuele is (tekst is intussen gewijzigd → UI herlaadt).

### 3. Toestemming intrekken — `POST /public/events/{slug}/consent/revoke`
Zet `revoked_at`, wist gecachte resultaten van die sessie. 204.

### 4. Zoeken — `POST /public/events/{slug}/search`
- Vereist geldige sessie + actieve consent, anders **403 `CONSENT_REQUIRED`**.
- `multipart/form-data`, veld `selfie` (jpeg, max 8 MB; client verkleint vooraf naar ~1280 px).
- Verwerking (alles in-memory):
  1. decode → detecteer gezichten
  2. 0 gezichten → 422 `NO_FACE_FOUND`; >1 gezicht → 422 `MULTIPLE_FACES`; te klein/wazig (det_score < 0.7 of bbox < 112 px) → 422 `FACE_TOO_SMALL`
  3. embedding → query (zie onder) → bytes + embedding uit scope, `del`
- Response:
```jsonc
{
  "search_id": "c1f…",          // verwijst naar cache (stap 2), geen biometrie
  "matches": [
    { "picture_id": 901, "score": 0.71, "confidence": "high",   "thumb_url": "…", "taken_at": "…", "album_name": "Avond" },
    { "picture_id": 455, "score": 0.49, "confidence": "medium", "thumb_url": "…", "taken_at": "…", "album_name": "Podium" }
  ],
  "total": 2
}
```
- `confidence`: `high` ≥ T_high, `medium` tussen T_low en T_high. Onder T_low niet tonen. **Drempels komen uit de PoC-kalibratie** (startwaarden in config, bv. `MATCH_T_HIGH=0.55`, `MATCH_T_LOW=0.42` cosine similarity — te valideren!).
- Query (één event, beste score per foto):
```sql
SELECT DISTINCT ON (f.picture_id) f.picture_id, 1 - (f.embedding <=> :q) AS score
FROM faces f JOIN pictures p ON p.id = f.picture_id
WHERE f.event_id = :event_id AND p.hidden = false
  AND (f.embedding <=> :q) < (1 - :t_low)
ORDER BY f.picture_id, f.embedding <=> :q;
-- daarna in Python sorteren op score desc, max 500
```
- **Nooit** de selfie of embedding loggen. Ook geen request-body logging in middleware/Sentry voor deze route.

### 5. Resultaten opnieuw ophalen — `GET /public/search/{search_id}` (stap 2)
Uit Redis, TTL 1 u, alleen voor dezelfde `visitor_session`. 404 na verloop → UI vraagt nieuwe selfie.

### 6. Downloaden
| Route | Opmerking |
|---|---|
| `GET /public/pictures/{id}/download?search_id=` | 302 naar signed URL van het origineel. Alleen als `picture_id` in het resultaat van die `search_id` zat → anders 404. Telt `downloads` (geaggregeerd) |
| `POST /public/downloads/zip` | body `{search_id, picture_ids[]}` → zip streamen (stap 3; max 200 foto's) |

### 7. Verwijderverzoek — `POST /public/pictures/{id}/removal-request` (stap 3)
Body `{ "search_id": "…", "reason": "…" }` → foto meteen `hidden`, verzoek naar dashboard. 202.

---

## Configuratie (env)

| Variabele | Voorbeeld | Stap |
|---|---|---|
| `POSTGRES_*`, `DATABASE_HOST/PORT` | bestaat | 1 |
| `STORAGE_BACKEND` | `local` \| `s3` | 1 |
| `STORAGE_LOCAL_DIR` | `./data/storage` | 1 |
| `S3_ENDPOINT, S3_BUCKET, S3_ACCESS_KEY, S3_SECRET_KEY` | MinIO lokaal | 1–4 |
| `FACE_MODEL` | `buffalo_l` | 1 |
| `FACE_MIN_DET_SCORE` | `0.6` | 1 |
| `MATCH_T_HIGH`, `MATCH_T_LOW` | uit kalibratie | 1 |
| `JWT_SECRET`, `JWT_EXPIRE_MINUTES` | — / `60` | 2 |
| `REDIS_URL` | `redis://localhost:6379/0` | 2 |
| `PUBLIC_BASE_URL` | `https://rubio.example/e/` | 3 |
