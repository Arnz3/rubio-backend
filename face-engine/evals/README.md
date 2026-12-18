# face-engine — evals

Draaien: `FACE_EVAL_DATA=~/rubio-evaldata uv run python evals/run_evals.py [--priority must]`

## Testdata (niet in git)
```
$FACE_EVAL_DATA/
  people/<persoon>/selfie_*.jpg      # 2–3 selfies per persoon, verschillende omstandigheden
  event/*.jpg                        # eventfoto's (groepen, podium, donker, opzij)
  labels.csv                         # filename,persoon[,tag]   (één rij per persoon op de foto; tag=hard voor FE-Q-04)
  edge/                              # no_face.jpg, two_faces.jpg, tiny_face.jpg, corrupt.jpg, rotated_exif.jpg, selfie_with_background_person.jpg
```
Gebruik enkel foto's van mensen die daar uitdrukkelijk mee akkoord gaan (bv. jezelf, vrienden, een eigen test-event).

## Metrieken
- **Recall@event**: van alle foto's waarop persoon X staat, welk deel komt terug (high + medium)?
- **Precision@high**: van wat als `high` terugkomt, welk deel is echt persoon X?
- **Precision@medium**: idem voor `medium` (mag lager: wordt als "misschien" getoond)

## Zonder echte data
`uv run python evals/run_evals.py --synthetic` draait FE-SC-*, FE-EMB-*, FE-PERF-* en FE-PRIV-* op gegenereerde
beelden (scikit-image astronaut, publiek domein). Handig als rooktest; de kwaliteitsevals (FE-Q-*) vragen echte data.
Ontbrekende bestanden in `edge/` worden per case aangevuld met de synthetische versie.

## Snelheid
Detectie op 1920 px kost ~450 ms op 4 vCPU, plus ~60 ms per gevonden gezicht (embedding). FE-PERF-02 haalt
< 1500 ms tot ~15 gezichten per foto; drukke groepsfoto's duren langer (worker draait asynchroon; GPU via `providers`).
