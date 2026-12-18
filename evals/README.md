# rubio-backend — evals

Systeemgedrag van de API, als scenario's. Uitvoeren als pytest-suite in `evals/` met een test-DB en een **fake face-engine** (vaste embeddings per "persoon"), zodat ze snel en deterministisch zijn:

`uv run pytest evals/ -m must`

Elke case in `cases.yaml` wordt één testfunctie `test_<id>` (bv. `test_API_PRIV_01`). Markers: `@pytest.mark.must` / `should`.
De echte matchingkwaliteit wordt in `face-engine/evals` gemeten, niet hier.
