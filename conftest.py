"""Gedeelde test-setup voor de API (en straks de worker).

Staat in de repo-root i.p.v. in `tests/`: `face-engine/tests` is ook een package `tests` met een
conftest, en twee keer `tests.conftest` botst in pytest. Fixtures hier zijn beschikbaar voor alle
testmappen van de workspace; ze maken pas verbinding met de database als een test ze gebruikt.

- Aparte testdatabase: ``TEST_POSTGRES_DB`` of standaard ``<POSTGRES_DB>_test``. Wordt aangemaakt als ze
  nog niet bestaat en bij elke testrun met ``alembic upgrade head`` op het laatste schema gezet.
- Per test één transactie die na de test wordt teruggedraaid; ``session.commit()`` in de services wordt
  een savepoint, zodat tests elkaar niet beïnvloeden.
- ``client`` is een ``TestClient`` waarin ``get_session`` naar die sessie wijst.
"""

from __future__ import annotations

import os
from collections.abc import Generator
from pathlib import Path

import pytest
from dotenv import load_dotenv

# Env klaarzetten vóór rubio_api geïmporteerd wordt (Settings leest bij import).
# Volgorde: echte env-variabelen > .env > standaardwaarden hieronder.
load_dotenv()
for _key, _default in {
    "POSTGRES_USER": "rubio",
    "POSTGRES_PASSWORD": "rubio",
    "POSTGRES_DB": "rubio",
    "DATABASE_HOST": "localhost",
    "DATABASE_PORT": "5432",
}.items():
    os.environ.setdefault(_key, _default)

TEST_DB = os.environ.get("TEST_POSTGRES_DB") or f"{os.environ['POSTGRES_DB']}_test"
# Zowel de app (Settings) als alembic/env.py lezen POSTGRES_DB → beide wijzen nu naar de testdatabase.
os.environ["POSTGRES_DB"] = TEST_DB

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.engine import Engine, make_url  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from rubio_api.config import settings  # noqa: E402
from rubio_api.database import get_session  # noqa: E402
from rubio_api.main import app  # noqa: E402

ROOT = Path(__file__).resolve().parent


def _ensure_database(url: str) -> None:
    db_name = make_url(url).database
    admin = create_engine(make_url(url).set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        exists = conn.scalar(text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": db_name})
        if not exists:
            conn.execute(text(f'CREATE DATABASE "{db_name}"'))
    admin.dispose()


@pytest.fixture(scope="session")
def engine() -> Generator[Engine]:
    url = settings.database_url
    assert make_url(url).database == TEST_DB, "tests mogen nooit tegen de dev-database draaien"
    _ensure_database(url)

    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "alembic"))
    command.upgrade(cfg, "head")

    eng = create_engine(url)
    yield eng
    eng.dispose()


@pytest.fixture
def db(engine: Engine) -> Generator[Session]:
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False)
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def client(db: Session) -> Generator[TestClient]:
    app.dependency_overrides[get_session] = lambda: db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


# --- kleine factories via de API ------------------------------------------------------------------


@pytest.fixture
def make_user(client: TestClient):
    counter = iter(range(1, 10_000))

    def _make(**overrides) -> dict:
        n = next(counter)
        body = {"email": f"user{n}@example.com", "name": f"User {n}", "password": "geheim123"} | overrides
        r = client.post("/v1/user/", json=body)
        assert r.status_code == 201, r.text
        return r.json()

    return _make


@pytest.fixture
def make_org(client: TestClient, make_user):
    counter = iter(range(1, 10_000))

    def _make(**overrides) -> dict:
        n = next(counter)
        owner_id = overrides.pop("owner_id", None) or make_user()["id"]
        body = {"name": f"Org {n}", "contact_email": f"org{n}@example.com", "owner_id": owner_id} | overrides
        r = client.post("/v1/organization/", json=body)
        assert r.status_code == 201, r.text
        return r.json()

    return _make


@pytest.fixture
def make_event(client: TestClient, make_org):
    def _make(**overrides) -> dict:
        organizer_id = overrides.pop("organizer_id", None) or make_org()["id"]
        body = {"name": "Kerstmarkt", "organizer_id": organizer_id} | overrides
        r = client.post("/v1/event/", json=body)
        assert r.status_code == 201, r.text
        return r.json()

    return _make


@pytest.fixture
def make_album(client: TestClient, make_event):
    def _make(**overrides) -> dict:
        event_id = overrides.pop("event_id", None) or make_event()["id"]
        body = {"name": "Avond", "event_id": event_id} | overrides
        r = client.post("/v1/album/", json=body)
        assert r.status_code == 201, r.text
        return r.json()

    return _make
