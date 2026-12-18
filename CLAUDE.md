# Claude Code — rubio-backend

Lees `DESIGN.md`, `SCOPE.md` en de relevante delen van `docs/02-API-spec.md`, `docs/01-Datamodel.md` en `docs/03-Taken-per-stap.md` voor je begint.

Regels:
- Routers dun, logica in `services/`, services gooien `DomainError(code, message, status)`.
- SQLAlchemy is sync → endpoints als `def`, niet `async def`.
- Elke modelwijziging = Alembic-migratie (autogenerate, daarna nalezen), upgrade én downgrade testen.
- Selfie-bytes en embeddings nooit opslaan of loggen. Geen request-body logging op `/public/*/search`.
- Foutcodes exact zoals in de API-spec (`NO_FACE_FOUND`, `CONSENT_REQUIRED`, …).
- Na elke taak: `uv run pytest` en `uv run pytest evals/ -m must`; rapporteer per eval-id.
- `face-engine` gebruik je als dependency; in tests vervang je het door een fake met vaste embeddings.
