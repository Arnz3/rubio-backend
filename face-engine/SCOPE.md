# face-engine — SCOPE

## In scope
- Detectie + embeddings (InsightFace, ONNX runtime, CPU; GPU optioneel via providers)
- Selfie-kwaliteitscheck met foutcodes `NO_FACE_FOUND`, `MULTIPLE_FACES`, `FACE_TOO_SMALL`, `IMAGE_UNREADABLE`
- Confidence-niveaus op basis van drempels
- Kalibratiescript + rapport (`kalibratie.md`)
- Eval-runner voor kwaliteit, privacy en snelheid

## Buiten scope
- Opslag van embeddings (dat doet `rubio-backend`/`worker` in pgvector)
- HTTP-endpoints, authenticatie, toestemming
- Clusteren van personen over foto's heen ("alle mensen op dit event") — expliciet niet: dat zou profielen maken
- Leeftijd, geslacht, emotie of andere attributen — niet berekenen, niet teruggeven
- Liveness / anti-spoofing (later bekijken als misbruik blijkt)

## Klaar als (Definition of Done)
- [ ] `detect`, `check_selfie`, `confidence` geïmplementeerd met type hints en unit tests
- [ ] Kalibratie gedraaid op een eigen gelabelde set van ≥ 10 personen en ≥ 300 foto's; drempels in `.env.example`
- [ ] Alle evals in `evals/cases.yaml` met prioriteit `must` slagen
- [ ] Geen afbeelding, embedding of bestandsnaam van een selfie in logs (eval `FE-PRIV-01`)
- [ ] Licentievraag over het model beantwoord en genoteerd in `../docs/06-Beslissingen.md` (B10)

## Gebruikt door
`rubio-backend` (search), `worker` (verwerking).
