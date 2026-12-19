def test_health(client):
    r = client.get("/health/")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_endpoints_are_sync(client):
    """Taak 0.1: endpoints met een sync Session zijn `def`, zodat FastAPI ze in een threadpool draait."""
    import inspect

    from fastapi.routing import APIRoute

    from rubio_api.main import app

    async_routes = [
        r.path for r in app.routes if isinstance(r, APIRoute) and inspect.iscoroutinefunction(r.endpoint)
    ]
    assert async_routes == []


def test_pgvector_available(db):
    """Taak 0.7: de Postgres-image (pgvector/pgvector:pg16) kan de vector-extensie aanmaken."""
    from sqlalchemy import text

    db.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    assert db.scalar(text("SELECT extname FROM pg_extension WHERE extname = 'vector'")) == "vector"
