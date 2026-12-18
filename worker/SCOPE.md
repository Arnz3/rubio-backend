# worker — SCOPE

## In scope
- Celery + Redis setup, beat-schedule
- Taken uit DESIGN.md met retries, idempotentie, metrics
- Lokale draai via docker-compose (`worker`-service)

## Buiten scope
- HTTP-endpoints (→ `rubio-backend`)
- Gezichtslogica zelf (→ `face-engine`)
- Autoscaling op Kubernetes (pas als monitoring dat aantoont; zie Stappenplan fase 6)

## Klaar als
- Taken 2.4–2.7 en 2.11 uit `../docs/03-Taken-per-stap.md` afgevinkt
- Alle `must`-evals slagen
- 500 foto's uploaden → upload-response < 3 s, alle foto's `done` of `failed`, nooit blijven hangen in `processing`
