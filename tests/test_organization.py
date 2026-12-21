def test_create_and_list_organization(client, make_org):
    org = make_org(name="Rubio BV")
    r = client.get("/v1/organization/")
    assert r.status_code == 200
    assert org in r.json()


def test_duplicate_contact_email_conflict(client, make_org, make_user):
    org = make_org()
    body = {"name": "Andere", "contact_email": org["contact_email"], "owner_id": make_user()["id"]}
    assert client.post("/v1/organization/", json=body).status_code == 409


def test_update_and_delete_organization(client, make_org):
    org = make_org()
    r = client.put(f"/v1/organization/{org['id']}", json={"vat_number": "BE0123456789"})
    assert r.status_code == 200
    assert r.json()["vat_number"] == "BE0123456789"

    assert client.delete(f"/v1/organization/{org['id']}").status_code == 204
    assert client.get(f"/v1/organization/{org['id']}").status_code == 404


def test_organization_not_found(client):
    assert client.get("/v1/organization/999999").status_code == 404
