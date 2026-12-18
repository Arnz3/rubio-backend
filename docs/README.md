---
tags: [projecten, rubio-bv, face-recognition, docs]
created: 2026-12-17
related: "[[Architectuur]] [[Backend]] [[Stappenplan]]"
---

# Bouwdocumentatie Rubio (event-foto's)

> Werkdocumenten om het bouwen vlot te laten lopen. Ze bouwen verder op [[Architectuur]], [[Backend]] en [[Stappenplan]] en op de huidige stand van de repo `Arnz3/rubio-backend` (stand 17 dec 2026: CRUD voor user/organization/event/album/picture, nog geen upload, auth, gezichten of search).

## Leesvolgorde

| # | Document | Gebruik het als je… |
|---|---|---|
| 1 | [[01-Datamodel]] | tabellen, migraties of SQLAlchemy-modellen schrijft |
| 2 | [[02-API-spec]] | een endpoint bouwt of de frontend koppelt |
| 3 | [[03-Taken-per-stap]] | wil weten wat je deze week bouwt en wanneer iets "af" is |
| 4 | [[04-Dev-setup-en-conventies]] | lokaal opzet, code structureert, test of een PR maakt |
| 5 | [[05-UI-flows]] | schermen bouwt voor bezoeker (mobiel web) of organisator (dashboard) |
| 6 | [[06-Beslissingen]] | wil weten *waarom* iets zo gekozen is (kort beslissingslog) |

De klikbare UI-mockups (9 schermen, RUBIO-huisstijl): https://claude.ai/artifact/HAkWb4ntmJ1WBBuJWSYZmu

## De vier stappen in één oogopslag

| Stap | Periode | Resultaat |
|---|---|---|
| 1 | januari 2027 | Upload → gezichten → search werkt end-to-end (synchroon) |
| 2 | februari 2027 | JWT-auth + Redis-queue + aparte worker |
| 3 | maart–april 2027 | Organisator-dashboard + mobiele webpagina voor bezoekers (QR → toestemming → selfie → eigen foto's). Flutter later. |
| 4 | mei–juni 2027 | EU-hosting, monitoring, echte test op een event. Live in zomer 2027 |

## Drie regels die overal gelden

1. **De selfie van een bezoeker wordt nooit opgeslagen.** Niet op disk, niet in de DB, niet in logs, niet in Redis. Embedding in-memory, request klaar → weg.
2. **Elke zoekopdracht is beperkt tot één event.** Altijd `WHERE event_id = …` op gezichten. Geen enkele query zoekt over events heen.
3. **Geen search zonder geldige toestemming.** Het search-endpoint weigert (403) zonder actieve consent voor dat event.
