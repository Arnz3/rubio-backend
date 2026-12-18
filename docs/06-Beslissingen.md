---
tags: [projecten, rubio-bv, docs, beslissingen]
created: 2026-12-17
related: "[[README]]"
---

# 06 — Beslissingen en open vragen

> Kort log. Nieuwe beslissing = nieuwe regel bovenaan. Status: ✅ besloten · ❓ open · 💡 voorstel (nog te bevestigen).

| # | Onderwerp | Status | Keuze / voorstel | Waarom |
|---|---|---|---|---|
| B1 | Selfie bewaren | ✅ | Nooit; embedding in-memory per request | [[Backend]]: kleinste juridisch risico |
| B2 | Vector-opslag | ✅ | pgvector in dezelfde Postgres | één DB, simpel; Qdrant pas bij zeer grote events |
| B3 | Index | 💡 | Eerst exacte scan met `event_id`-filter, HNSW pas > ~100k gezichten/event | exact = geen gemiste foto's; per event is het klein genoeg |
| B4 | Bezoeker-identiteit | 💡 | Anonieme `visitor_session` (cookie/token), geen account | minste frictie; consent toch koppelbaar aan sessie |
| B5 | Resultaten tonen | 💡 | Twee niveaus: "Dit ben jij" / "Misschien jij" | eerlijk over onzekerheid, minder klachten bij vals positief |
| B6 | Verwijderverzoek | 💡 | Foto meteen verbergen, organisator beslist daarna | veilige default voor betrokkene |
| B7 | Upload-route | 💡 | MVP: multipart via API in batches; later presigned uploads | eenvoud eerst |
| B8 | Queue | 💡 | Celery + Redis | volwassen, retries, beat voor opkuis; RQ is lichter alternatief |
| B9 | Frontend stack | ❓ | SvelteKit/Next.js (één project, 2 delen) **of** Jinja2+htmx voor dashboard + kleine JS-pagina voor bezoeker | beslissen vóór 1 maart |
| B10 | Face-model licentie | ❓ | InsightFace-pretrained modellen (o.a. `buffalo_l`) zijn standaard enkel voor niet-commercieel gebruik; commerciële licentie via insightface.ai of alternatief model | **vóór livegang** uitklaren — raakt ook kalibratie |
| B11 | Hosting | ❓ | Scaleway / OVH / Hetzner (EU) | stap 4; GPU nodig? → meten in loadtest |
| B12 | Drempelwaarden | ❓ | uit kalibratie-script (taak 1.8) | hangt af van model + testset |
| B13 | Organisatie-leden | 💡 | MVP: enkel owner; `organization_members` later | scope klein houden |
| B14 | Bewaartermijn default | ❓ | voorstel 90 dagen foto's, 30 dagen zoeken open | juridisch te bevestigen in DPIA (Arno) |
