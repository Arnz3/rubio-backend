# Claude Code — infra

Lees `DESIGN.md` en `SCOPE.md`.

Regels:
- Nooit secrets in bestanden die in git komen; gebruik `.env.example` met placeholders.
- Alles EU-hosted; vraag bevestiging voor je iets aanmaakt bij een cloudprovider of iets in productie wijzigt.
- Elke wijziging aan compose-bestanden: `docker compose config` moet slagen en `docker compose up` lokaal moet gezond worden (healthchecks).
