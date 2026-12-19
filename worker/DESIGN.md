# worker — DESIGN

> Achtergrondverwerking los van de API (stap 2). Neemt taken van een Redis-queue, gebruikt `face-engine` voor gezichten en de modellen/services van `rubio-backend` voor de database. Schaalt horizontaal: meer workers = sneller verwerken bij piekuploads.

## Taken

| Taak | Trigger | Doet |
|---|---|---|
| `process_picture(picture_id)` | upload-endpoint | origineel lezen → EXIF-rotatie → thumbnail 512 px webp → `face_engine.detect` → faces opslaan → status `done`, `face_count` |
| `reprocess_picture(picture_id)` | dashboard "opnieuw" | faces van die foto wissen, daarna `process_picture` |
| `cleanup_retention()` | Celery beat, dagelijks 03:00 | events met `delete_after < now`: faces → storage-objecten → pictures wissen, status `archived` |
| `close_search()` | beat, elk uur | `search_open_until < now` → status `closed` |
| `expire_sessions()` | beat, elk uur | verlopen `visitor_sessions` wissen |

## Ontwerpregels
- **Idempotent**: `process_picture` twee keer draaien geeft hetzelfde resultaat (eerst bestaande faces van die foto wissen, in één transactie met de inserts).
- **Retries**: max 3, exponentiële backoff (10 s, 60 s, 5 min). Daarna `status=failed` + `error` (korte tekst, geen stacktrace naar de UI).
- **Eén foto per taak**, niet per batch: een kapotte foto blokkeert de rest niet.
- **Model 1× laden per workerproces** (`worker_process_init` signal).
- **Concurrency**: CPU: `-c` = aantal cores / 2 (ONNX gebruikt zelf threads). GPU: 1 proces per GPU.
- **Metrics** (Prometheus): queue-lengte, verwerkingstijd per foto (p50/p95), aantal failed.

## Structuur
```
worker/
  pyproject.toml   # workspace-lid; deps: rubio-api, rubio-face-engine (beide `workspace = true`), celery[redis], pillow
  src/rubio_worker/
    app.py         # Celery app + beat schedule
    tasks.py       # dunne wrappers rond services
    processing.py  # process_picture-logica
    retention.py
  tests/
  evals/
```
Zelfde Docker-image als de API mag ook (ander `command`), zie `../infra`.
