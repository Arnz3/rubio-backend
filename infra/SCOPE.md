# infra — SCOPE

## In scope
- Lokale compose met alle services (stap 2)
- Staging en productie op EU-VM's, HTTPS, backups, monitoring, alarmen (stap 4)
- Loadtest-opzet (Locust) voor "iedereen zoekt tegelijk na het event"

## Buiten scope
- Kubernetes, multi-regio, autoscaling (fase 6, enkel als nodig)
- CDN-optimalisatie voorbij een simpele CDN vóór de bucket

## Klaar als
- Taken 4.1–4.7 uit `../docs/03-Taken-per-stap.md` afgevinkt
- Alle `must`-evals slagen op staging vóór het test-event
