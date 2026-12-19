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
