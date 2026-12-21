from sqlalchemy import func, select, text

from rubio_api.models import Album, Event, Picture


def test_create_and_get_event(client, make_event):
    event = make_event(name="Zomerfeest", start="2027-07-01T18:00:00")
    r = client.get(f"/v1/event/{event['id']}")
    assert r.status_code == 200
    assert r.json()["name"] == "Zomerfeest"


def test_update_and_delete_event(client, make_event):
    event = make_event()
    r = client.put(f"/v1/event/{event['id']}", json={"name": "Hernoemd"})
    assert r.status_code == 200
    assert r.json()["name"] == "Hernoemd"

    assert client.delete(f"/v1/event/{event['id']}").status_code == 204
    assert client.get(f"/v1/event/{event['id']}").status_code == 404


def test_event_not_found(client):
    assert client.get("/v1/event/999999").status_code == 404


def test_delete_event_cascades_in_db(db, make_album):
    """Taak 0.4: ON DELETE CASCADE in de database zelf, ook buiten de ORM om."""
    album = make_album()
    db.add(Picture(album_id=album["id"], full_url="cascade/full.jpg", thumb_url=None))
    db.flush()
    event_id = album["event_id"]

    db.execute(text("DELETE FROM events WHERE id = :id"), {"id": event_id})
    db.expire_all()

    assert db.scalar(select(func.count()).select_from(Event).where(Event.id == event_id)) == 0
    assert db.scalar(select(func.count()).select_from(Album).where(Album.id == album["id"])) == 0
    assert db.scalar(select(func.count()).select_from(Picture).where(Picture.album_id == album["id"])) == 0


def test_delete_event_via_api_removes_albums_and_pictures(client, db, make_album):
    album = make_album()
    r = client.post("/v1/picture/", json={"album_id": album["id"]})
    assert r.status_code == 201
    picture_id = r.json()["id"]

    assert client.delete(f"/v1/event/{album['event_id']}").status_code == 204
    assert client.get(f"/v1/album/{album['id']}").status_code == 404
    assert client.get(f"/v1/picture/{picture_id}").status_code == 404
