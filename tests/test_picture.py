from rubio_api.models import Picture


def test_create_and_get_picture(client, make_album):
    album = make_album()
    r = client.post("/v1/picture/", json={"album_id": album["id"]})
    assert r.status_code == 201
    pic = r.json()

    r = client.get(f"/v1/picture/{pic['id']}")
    assert r.status_code == 200
    assert r.json()["album_id"] == album["id"]


def test_picture_without_thumbnail(client, db, make_album):
    """Taak 0.3: thumb_url is nullable in het model → geen 500 bij een foto zonder thumbnail."""
    album = make_album()
    pic = Picture(album_id=album["id"], full_url="zonder-thumb/full.jpg", thumb_url=None)
    db.add(pic)
    db.flush()

    r = client.get(f"/v1/picture/{pic.id}")
    assert r.status_code == 200
    assert r.json()["thumb_url"] is None

    r = client.get("/v1/picture/")
    assert r.status_code == 200
    assert any(p["id"] == pic.id and p["thumb_url"] is None for p in r.json())


def test_update_and_delete_picture(client, make_album):
    album = make_album()
    other = make_album(event_id=album["event_id"])
    pic = client.post("/v1/picture/", json={"album_id": album["id"]}).json()

    r = client.put(f"/v1/picture/{pic['id']}", json={"album_id": other["id"]})
    assert r.status_code == 200
    assert r.json()["album_id"] == other["id"]

    assert client.delete(f"/v1/picture/{pic['id']}").status_code == 204
    assert client.get(f"/v1/picture/{pic['id']}").status_code == 404


def test_picture_not_found(client):
    assert client.get("/v1/picture/999999").status_code == 404
