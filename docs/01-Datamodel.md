---
tags: [projecten, rubio-bv, docs, datamodel]
created: 2026-12-17
related: "[[README]] [[02-API-spec]]"
---

# 01 — Datamodel

> Doelmodel voor stap 1 t.e.m. 3. **Vet** = nieuw t.o.v. de huidige `initial_schema`-migratie. Namen volgen de bestaande code (`Picture`, `organizer_id`, enkelvoudige routers), niet de oudere notitie [[Backend]] (`photos`).

## Overzicht

```
users ──< organizations ──< events ──< albums ──< pictures ──< faces (vector 512)
  (owner_id)    (organizer_id)    │                  │
                                  ├──< consents      └── processing status (op picture)
                                  └──< visitor_sessions
                                  └──< removal_requests >── pictures
```

## Tabellen

### users (bestaat)
| Kolom | Type | Opmerking |
|---|---|---|
| id | int PK | |
| email | str unique | lowercase opslaan |
| name | str | |
| hashed_password | str | bcrypt (bestaat in `core/security.py`) |
| **created_at** | timestamptz | default now() |
| **is_admin** | bool | default false; enkel voor platform-beheer |

### organizations (bestaat)
| Kolom | Type | Opmerking |
|---|---|---|
| id, name, contact_email, vat_number, owner_id | | bestaand |
| **created_at** | timestamptz | |

> Later (niet in MVP): `organization_members(user_id, organization_id, role)` als meerdere mensen per organisatie moeten inloggen. Tot dan: owner = enige gebruiker.

### events (bestaat, uitbreiden)
| Kolom | Type | Opmerking |
|---|---|---|
| id, name, organizer_id, start, end | | bestaand |
| **slug** | str unique | publieke, niet-raadbare id in de QR-URL, bv. `zomerbar-2027-k7f3q` (naam + 5 random tekens) |
| **status** | enum `draft` / `published` / `closed` / `archived` | bezoekers kunnen enkel zoeken bij `published` |
| **location** | str null | |
| **cover_picture_id** | int FK null | coverfoto op de bezoekerspagina |
| **search_open_until** | timestamptz null | na deze datum: zoeken dicht (bv. 30 dagen na event) |
| **delete_after** | timestamptz | bewaartermijn: gezichten + foto's worden hierna gewist. Verplicht bij `published` |
| **consent_version** | str | welke versie van de toestemmingstekst geldt, bv. `2027-01` |
| **created_at / updated_at** | timestamptz | |

### albums (bestaat)
| Kolom | Type | Opmerking |
|---|---|---|
| id, name, event_id | | bestaand. **FK met `ondelete="CASCADE"`** toevoegen (nu ontbreekt die) |
| **position** | int default 0 | volgorde in dashboard/galerij |

### pictures (bestaat, uitbreiden)
| Kolom | Type | Opmerking |
|---|---|---|
| id, album_id | | bestaand, FK `ondelete="CASCADE"` |
| ~~full_url / thumb_url~~ → **storage_key** | str unique | sleutel in object storage, bv. `events/12/pictures/8f3c….jpg`. URL's worden **berekend** (signed URL), niet opgeslagen |
| **thumb_key** | str null | `…/thumb_512.webp` |
| **original_filename** | str | |
| **sha256** | char(64) | dubbele uploads in hetzelfde event weigeren/overslaan |
| **width / height** | int | |
| **taken_at** | timestamptz null | uit EXIF, voor sorteren |
| **status** | enum `uploaded` / `processing` / `done` / `failed` | verwerkingsstatus |
| **error** | str null | bij `failed` |
| **face_count** | int default 0 | |
| **hidden** | bool default false | verborgen na verwijderverzoek of door organisator |
| **created_at** | timestamptz | |

Index: `(album_id)`, unique `(album_id, sha256)` — of op event-niveau via `event_id` (zie hieronder).

> Tip: zet ook **`event_id`** (gedenormaliseerd) op `pictures`. Dat maakt "alle foto's van event X" en de bewaartermijn-opkuis één simpele query zonder join.

### faces (**nieuw**)
| Kolom | Type | Opmerking |
|---|---|---|
| id | bigint PK | |
| picture_id | int FK → pictures, `ondelete=CASCADE` | |
| event_id | int FK → events, `ondelete=CASCADE` | **gedenormaliseerd** — de zoekfilter |
| bbox | int[4] of 4 kolommen `x,y,w,h` | in pixels van het origineel; nodig om in de UI het gezicht te markeren |
| det_score | real | detectiezekerheid; gezichten < 0.6 niet opslaan |
| embedding | `vector(512)` | InsightFace ArcFace (`buffalo_l`), **L2-genormaliseerd** |

Indexen:
- `btree (event_id)` — dit is de belangrijkste.
- HNSW pas toevoegen als een event > ~100k gezichten heeft: `CREATE INDEX ON faces USING hnsw (embedding vector_cosine_ops);` Tot dan is een exacte scan binnen één event snel genoeg én exact (geen recall-verlies). Bij HNSW + filter: `SET hnsw.iterative_scan = relaxed_order` (pgvector ≥ 0.8) zodat de event-filter geen resultaten wegfiltert.

### visitor_sessions (**nieuw**)
Anonieme bezoeker, geen account.

| Kolom | Type | Opmerking |
|---|---|---|
| id | uuid PK | staat in een httpOnly cookie / Bearer-token |
| event_id | int FK | sessie geldt voor één event |
| created_at, expires_at | timestamptz | bv. 24 u geldig |

### consents (**nieuw**)
Audit trail: rijen worden nooit aangepast behalve `revoked_at`.

| Kolom | Type | Opmerking |
|---|---|---|
| id | uuid PK | |
| event_id | int FK | |
| visitor_session_id | uuid FK | |
| consent_version | str | kopie van `events.consent_version` op dat moment |
| granted_at | timestamptz | |
| revoked_at | timestamptz null | |
| ip_hash | char(64) null | gesalte hash, enkel voor misbruikdetectie; geen ruw IP |

> Bewaartermijn consents = juridische keuze (DPIA). Technisch: niet mee cascaden met event-delete als je ze langer moet bewaren → dan `event_id` nullable + `ON DELETE SET NULL`.

### removal_requests (**nieuw, stap 3**)
"Haal deze foto van mij offline" vanuit de bezoekersgalerij.

| Kolom | Type | Opmerking |
|---|---|---|
| id | int PK | |
| picture_id | int FK | |
| event_id | int FK | |
| reason | str null | vrije tekst, optioneel |
| status | enum `open` / `approved` / `rejected` | |
| created_at, handled_at | timestamptz | |

Bij indienen: foto meteen `hidden = true` (veilige default), organisator beslist daarna.

## Wat we bewust NIET opslaan

- Selfie-afbeelding of selfie-embedding van de bezoeker.
- Zoekresultaten (welke foto's bij wie horen). In stap 2 mag het resultaat (lijst `picture_id`'s) max. 1 uur in Redis onder de `visitor_session_id` staan, zodat herladen niet opnieuw een scan vraagt. Dat is geen biometrie, maar wel koppelbaar → TTL kort houden.
- Statistieken per persoon. Tellers (aantal zoekopdrachten, downloads) enkel geaggregeerd per event.

## Opkuis (bewaartermijn)

Dagelijkse job (stap 2: Celery beat / cron):
1. `events.delete_after < now()` → verwijder `faces` van dat event, daarna objecten in storage, daarna `pictures`, status → `archived`.
2. `search_open_until < now()` → status `closed` (zoeken dicht, organisator ziet nog alles).
3. `visitor_sessions.expires_at < now()` → verwijderen.

## Migratievolgorde (Alembic)

1. `pgvector` extensie: `op.execute("CREATE EXTENSION IF NOT EXISTS vector")` — Docker-image wisselen naar `pgvector/pgvector:pg16`.
2. Kolommen op `events` (slug, status, …) + backfill slug voor bestaande rijen.
3. `pictures`: nieuwe kolommen, `full_url/thumb_url` droppen (er staat enkel testdata in).
4. `faces` tabel. In SQLAlchemy: `from pgvector.sqlalchemy import Vector` → `embedding: Mapped[list[float]] = mapped_column(Vector(512))`.
5. `visitor_sessions`, `consents`.
6. (stap 3) `removal_requests`.
