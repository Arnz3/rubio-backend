---
tags: [projecten, rubio-bv, docs, planning]
created: 2026-12-17
related: "[[README]] [[Stappenplan]] [[02-API-spec]]"
---

# 03 — Taken per stap, met acceptatiecriteria

> Elke taak is klein genoeg voor 1 branch / 1 PR (½–2 dagen). "Klaar als" = acceptatiecriteria: pas afvinken als dat aantoonbaar werkt (liefst met een test). Volgorde binnen een stap = aanbevolen bouwvolgorde.

---

## Stap 0 — Opkuis vóór je start (1–2 dagen, eind december)

| # | Taak | Klaar als |
|---|---|---|
| 0.1 | Endpoints met sync `Session` van `async def` naar `def` | Geen blokkerende DB-calls meer in de event loop (FastAPI draait `def` in een threadpool) |
| 0.2 | `GET /album/{id}` → 404 bij onbestaand | test `test_album_not_found` slaagt |
| 0.3 | `PictureRead.thumb_url` optioneel maken (model is nullable) | geen 500 bij foto zonder thumbnail |
| 0.4 | `ondelete="CASCADE"` op `albums.event_id` en `pictures.album_id` + migratie | event verwijderen ruimt albums/foto's op in DB |
| 0.5 | Test-setup: `pytest` + aparte testdatabase + `TestClient`, fixture die per test een transactie terugdraait | `uv run pytest` draait groen met ≥1 test per router |
| 0.6 | `ruff` + pre-commit, GitHub Action die lint + tests draait | PR toont groene check |
| 0.7 | Docker-image naar `pgvector/pgvector:pg16` | `CREATE EXTENSION vector` werkt lokaal |

---

## Stap 1 — Upload → gezichten → zoeken (januari)

Doel: met Swagger/curl een map foto's uploaden en met een selfie de juiste foto's terugkrijgen. Synchroon mag.

| # | Taak | Klaar als |
|---|---|---|
| 1.1 | **Storage-abstractie** `services/storage.py` met `put(key, bytes)`, `get(key)`, `delete(key)`, `url(key, expires)`; implementatie `LocalStorage` (map) en `S3Storage` (boto3, MinIO) | beide implementaties slagen voor dezelfde testsuite; `STORAGE_BACKEND` wisselt ze |
| 1.2 | Migratie events: `slug`, `status`, `delete_after`, `search_open_until`, `consent_version` | nieuw event krijgt automatisch unieke slug; bestaande rijen hebben een slug |
| 1.3 | Migratie pictures: `storage_key`, `thumb_key`, `sha256`, `status`, `face_count`, `width/height`, `taken_at`, `hidden`, `event_id` | `alembic upgrade head` + `downgrade -1` werken |
| 1.4 | **Upload-endpoint** `POST /album/{id}/pictures` (multipart, meerdere bestanden) | 50 jpg's in 1 request → 50 rijen + 50 objecten in storage; dubbele upload → `skipped: DUPLICATE`; pdf → `rejected`; >25 MB → `rejected` |
| 1.5 | **Face-service** `services/faces.py`: model 1× laden bij startup (lifespan), `detect(image) -> list[Face(bbox, det_score, embedding)]` | unit-test met 3 testfoto's (0, 1, groep) geeft juist aantal gezichten; embedding heeft lengte 512 en norm ≈ 1 |
| 1.6 | Migratie `faces` + SQLAlchemy-model met `Vector(512)` | tabel bestaat, insert/select van een vector werkt |
| 1.7 | **Verwerking** `process_picture(picture_id)`: lees uit storage → EXIF-rotatie corrigeren → thumbnail 512 px webp → gezichten opslaan → status `done` (of `failed` + error) | na upload staan faces in DB; kapotte jpg → `failed`, rest van de batch gaat door |
| 1.8 | **Kalibratie-script** `scripts/calibrate.py`: gelabelde testset (map per persoon) → precision/recall per drempel → advies T_low/T_high | rapport in `docs/kalibratie.md` met gekozen drempels; waarden in `.env.example` |
| 1.9 | **Search-endpoint** (voorlopig zonder consent-check): `POST /public/events/{slug}/search` | testset: van 5 testpersonen worden ≥90% van hun foto's gevonden met <5% foute foto's (definitieve cijfers uit 1.8); 0 gezichten → 422 `NO_FACE_FOUND`; 2 gezichten → 422 `MULTIPLE_FACES` |
| 1.10 | Garantie "selfie niet bewaard" | test die na search controleert: geen nieuwe bestanden in storage, geen nieuwe rijen in welke tabel ook; logging-config filtert deze route |
| 1.11 | `GET /picture/{id}` en lijsten geven signed/serveerbare URL's (lokaal: `/api/v1/files/{key}` met token) | thumbnail opent in de browser |

**Demo eind januari:** Postman-collectie of mini-HTML: event maken → 200 foto's uploaden → selfie → lijst thumbnails.

---

## Stap 2 — Auth + queue + worker (februari)

| # | Taak | Klaar als |
|---|---|---|
| 2.1 | `POST /auth/register`, `/auth/login` (OAuth2 form), `GET /auth/me` met JWT | Swagger "Authorize" werkt; verlopen token → 401 |
| 2.2 | Dependency `current_user` + `require_org_owner(org_id)`; toepassen op alle organisator-routes | test: user B kan event van user A niet lezen/wijzigen/verwijderen (404) — voor elke router |
| 2.3 | `organization.owner_id` uit token halen i.p.v. uit body | body-veld `owner_id` genegeerd/verwijderd |
| 2.4 | Redis + **Celery** (of RQ) in docker-compose; aparte `worker`-service met hetzelfde image | `docker compose up` start api + worker + redis + postgres |
| 2.5 | Upload zet `process_picture.delay(id)` op de queue i.p.v. synchroon | upload van 50 foto's antwoordt < 3 s; worker verwerkt ze daarna |
| 2.6 | Retries: max 3, exponentiële backoff; na 3× → `failed` | gesimuleerde fout → 3 pogingen zichtbaar in log, daarna `failed` |
| 2.7 | `GET /event/{id}/processing` tellers | tellers kloppen tijdens een lopende batch |
| 2.8 | Visitor sessions + **consent-endpoints**; search eist consent | search zonder consent → 403 `CONSENT_REQUIRED`; na revoke opnieuw 403 |
| 2.9 | Resultaat-cache in Redis (`search_id`, TTL 1 u) + `GET /public/search/{id}` | herladen binnen het uur zonder nieuwe selfie; andere sessie → 404 |
| 2.10 | Rate limiting op `/public/*` (bv. `slowapi` met Redis-backend) | 11e search binnen 10 min → 429 |
| 2.11 | Dagelijkse opkuis-taak (Celery beat): `delete_after`, `search_open_until`, sessies | test met event in het verleden → faces + objecten weg |
| 2.12 | `POST /event/{id}/publish` met checks | publish zonder `delete_after` → 400 met reden |

---

## Stap 3 — Dashboard + bezoekers-webpagina (maart–april)

**Technische keuze voorstel:** één frontend-project (bv. **SvelteKit** of **Next.js**) met twee delen: `/e/{slug}` (publiek, mobiel-eerst) en `/dashboard` (organisator). Alternatief met minder JS: FastAPI + Jinja2 + htmx voor het dashboard. Beslis vóór 1 maart (zie [[06-Beslissingen]]).

### 3A — Bezoekerspagina (mobiel web) — zie [[05-UI-flows]]
| # | Taak | Klaar als |
|---|---|---|
| 3.1 | Landingspagina event (naam, datum, cover, aantal foto's, 1 knop) | laadt < 1,5 s op 4G (Lighthouse mobiel ≥ 90) |
| 3.2 | Toestemmingsscherm (tekst uit API, aparte checkbox, geen voorafgevinkt vakje) | knop pas actief na aanvinken; weigeren → uitleg + terug |
| 3.3 | Selfie-scherm: `getUserMedia` frontcamera met ovaal-kader + fallback `<input type=file capture=user>` | werkt op iOS Safari + Android Chrome; camera geweigerd → fallback |
| 3.4 | Client-side verkleinen naar 1280 px jpeg vóór upload | request < 500 KB |
| 3.5 | Foutmeldingen per `code` (geen gezicht, meerdere, te klein) met concrete tip | elke code heeft eigen tekst + "opnieuw" |
| 3.6 | Resultaten: grid, "zeker" en "misschien jij" gescheiden, multi-select, download / alles downloaden | 100 resultaten scrollen vloeiend; download werkt op iOS (deel-sheet) |
| 3.7 | Fotodetail: groot, swipen, download, deel, "verwijder mij" | verwijderverzoek → foto verdwijnt meteen uit de lijst |
| 3.8 | "Mijn toestemming intrekken" altijd bereikbaar (footer) | intrekken → sessie wist, terug naar start |

### 3B — Organisator-dashboard
| # | Taak | Klaar als |
|---|---|---|
| 3.9 | Login + lijst events met status en tellers | |
| 3.10 | Event aanmaken (wizard: gegevens → bewaartermijn → toestemmingstekst) | event in `draft` met alle verplichte velden |
| 3.11 | Upload-scherm: drag & drop mappen, batches van 20, parallel 3, voortgangsbalk per bestand + totaal, hervatten na refresh | 1000 foto's uploaden zonder dat de tab vastloopt; mislukte bestanden opnieuw proberen met 1 klik |
| 3.12 | Verwerkingsstatus live (poll `/processing`) | teller loopt op tot `done` |
| 3.13 | Fotogrid per album: filter (alle / zonder gezichten / mislukt / verborgen), verbergen, verplaatsen, verwijderen | |
| 3.14 | "Test zelf" — organisator scant zichzelf en ziet wat een bezoeker ziet | zelfde search-endpoint, met preview-sessie |
| 3.15 | Publiceren + QR (png + A4-pdf affiche) + link kopiëren | checklist vóór publiceren toont wat ontbreekt |
| 3.16 | Verwijderverzoeken: lijst, goedkeuren (foto blijft weg) / afwijzen (foto terug) | |
| 3.17 | Statistieken event: zoekopdrachten, % met resultaat, downloads per dag | enkel geaggregeerd |

---

## Stap 4 — Productie + test-event (mei–juni)

| # | Taak | Klaar als |
|---|---|---|
| 4.1 | EU-hosting kiezen (Scaleway / OVH / Hetzner) — VM met GPU optioneel; object storage EU | alle data + backups fysiek in EU (gedocumenteerd voor DPIA) |
| 4.2 | Docker Compose productieprofiel + Traefik/Caddy met HTTPS | `https://` met A-score op SSL Labs |
| 4.3 | CDN of storage-public-URL's met korte signed URL's | thumbnails via CDN |
| 4.4 | Backups: dagelijkse `pg_dump` naar aparte bucket, restore getest | restore op schone machine gedocumenteerd en 1× uitgevoerd |
| 4.5 | Monitoring: Prometheus + Grafana (queue-lengte, verwerkingstijd/foto, search-latency p95), Sentry **zonder request bodies** | dashboard toont data tijdens loadtest |
| 4.6 | Loadtest (Locust): 2000 foto's verwerken + 200 gelijktijdige searches | search p95 < 2 s; verwerking-doorlooptijd gemeten en genoteerd |
| 4.7 | Security-check: rate limits, CORS strikt, upload-validatie, dependency-scan | checklist in `docs/security.md` afgevinkt |
| 4.8 | **Test-event** met echte organisator | na event: % bezoekers met resultaat, klachten, verwerkingstijd → bijsturen vóór zomer |

---

## Definition of Done (elke PR)

- [ ] Tests voor het nieuwe gedrag (happy path + minstens 1 foutpad)
- [ ] `ruff check` en `ruff format` schoon
- [ ] Alembic-migratie bij modelwijziging, `upgrade` én `downgrade` getest
- [ ] Nieuwe env-variabelen in `.env.example`
- [ ] Geen selfie/embedding/persoonsgegevens in logs
- [ ] Swagger-beschrijving (`summary`, response-model) ingevuld
