def test_create_and_get_user(client, make_user):
    user = make_user(email="arno@example.com", name="Arno")
    assert "password" not in user and "hashed_password" not in user

    r = client.get(f"/v1/user/{user['id']}")
    assert r.status_code == 200
    assert r.json() == user


def test_duplicate_email_conflict(client, make_user):
    make_user(email="dubbel@example.com")
    r = client.post("/v1/user/", json={"email": "dubbel@example.com", "name": "X", "password": "x"})
    assert r.status_code == 409


def test_update_and_delete_user(client, make_user):
    user = make_user()
    r = client.put(f"/v1/user/{user['id']}", json={"name": "Nieuw"})
    assert r.status_code == 200
    assert r.json()["name"] == "Nieuw"

    assert client.delete(f"/v1/user/{user['id']}").status_code == 204
    assert client.get(f"/v1/user/{user['id']}").status_code == 404


def test_user_not_found(client):
    assert client.get("/v1/user/999999").status_code == 404
    assert client.put("/v1/user/999999", json={"name": "x"}).status_code == 404
    assert client.delete("/v1/user/999999").status_code == 404
