# infra — DESIGN

> Alles om Rubio te draaien: lokaal (docker compose), staging en productie op EU-hosting. Geen Kubernetes tot monitoring aantoont dat het nodig is.

## Omgevingen
| Omgeving | Waar | Doel |
|---|---|---|
| local | eigen Mac, `docker compose up` | ontwikkelen |
| staging | 1 kleine VM (EU) | test-event, demo's |
| production | 1–2 VM's (EU) + managed object storage (EU) | live vanaf zomer 2027 |

## Productie (startopstelling)
```
Internet → Caddy (HTTPS, auto-certificaten) ─► api (2 replicas, uvicorn)
                                             ─► web (visitor + dashboard, static/SSR)
api ─► Postgres 16 + pgvector (zelfde VM, dagelijkse backup) ─► backup-bucket (EU, andere provider/regio)
api ─► Redis ◄─ worker (N replicas; GPU-VM optioneel)
api/worker ─► object storage S3 (EU), signed URLs, eventueel CDN ervoor
Prometheus + Grafana (+ Sentry zonder request bodies)
```

## Keuzes
- **EU-only**: alle data, backups en logging in de EU (DPIA). Providers: Scaleway, OVH of Hetzner (B11).
- **Caddy** boven Traefik: minder configuratie voor één VM.
- **Secrets** via `.env` op de server met rechten 600, nooit in git; later een secrets manager.
- **Backups**: `pg_dump` dagelijks + WAL-archivering optioneel; object storage versioning aan; restore maandelijks testen.
- **Monitoring-alarmen**: queue > 500 gedurende 10 min, search p95 > 2 s, foutpercentage 5xx > 2%, schijf > 80%, backup ouder dan 26 u.
- **Bewaartermijn geldt ook voor backups**: backups max 30 dagen bewaren, zodat gewiste gezichtsdata niet eindeloos in backups blijft.

## Structuur
```
infra/
  docker-compose.yml          # local: postgres(pgvector), redis, minio, api, worker, web
  docker-compose.prod.yml     # overrides productie
  Caddyfile
  monitoring/ prometheus.yml grafana/dashboards/*.json
  scripts/ backup.sh restore.sh
  evals/
```
