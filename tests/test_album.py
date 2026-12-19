def test_create_and_get_album(client, make_album):
    album = make_album(name="Receptie")
    r = client.get(f"/v1/album/{album['id']}")
    assert r.status_code == 200
    assert r.json() == album


def test_album_not_found(client):
    """Taak 0.2: onbestaand album → 404 i.p.v. 500."""
    r = client.get("/v1/album/999999")
    assert r.status_code == 404
    assert client.put("/v1/album/999999", json={"name": "x"}).status_code == 404
    assert client.delete("/v1/album/999999").status_code == 404


def test_update_and_delete_album(client, make_album):
    album = make_album()
    r = client.put(f"/v1/album/{album['id']}", json={"name": "Dansvloer"})
    assert r.status_code == 200
    assert r.json()["name"] == "Dansvloer"

    assert client.delete(f"/v1/album/{album['id']}").status_code == 204
    assert client.get(f"/v1/album/{album['id']}").status_code == 404
