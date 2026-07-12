def test_register_returns_token(client):
    response = client.post("/v1/auth/register", json={"email": "a@trawl.dev"})

    assert response.status_code == 200
    assert response.json()["token"]


def test_register_duplicate_email_rejected(client):
    client.post("/v1/auth/register", json={"email": "a@trawl.dev"})

    response = client.post("/v1/auth/register", json={"email": "a@trawl.dev"})

    assert response.status_code == 409


def test_me_requires_valid_token(client, auth_headers):
    assert client.get("/v1/me").status_code == 401
    assert client.get("/v1/me", headers={"Authorization": "Bearer nope"}).status_code == 401

    response = client.get("/v1/me", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["email"] == "dev@trawl.dev"
