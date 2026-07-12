from sqlmodel import Session, select

from trawl_cloud.models import ProviderCredential


def test_put_and_list_provider_masks_and_encrypts_key(client, engine, auth_headers):
    response = client.put(
        "/v1/providers/exa",
        headers=auth_headers,
        json={"api_key": "exa-supersecret", "enabled": True},
    )

    assert response.status_code == 200
    assert response.json()["provider"] == "exa"
    assert response.json()["masked"].endswith("cret")
    assert "supersecret" not in response.json()["masked"]

    listed = client.get("/v1/providers", headers=auth_headers)

    assert listed.status_code == 200
    assert listed.json() == [
        {"provider": "exa", "enabled": True, "base_url": None, "mode": "crawl"}
    ]

    with Session(engine) as session:
        credential = session.exec(select(ProviderCredential)).one()
    assert credential.ciphertext != "exa-supersecret"


def test_put_is_upsert(client, auth_headers):
    client.put("/v1/providers/exa", headers=auth_headers, json={"api_key": "key-one"})
    client.put(
        "/v1/providers/exa",
        headers=auth_headers,
        json={"api_key": "key-two", "enabled": False},
    )

    assert client.get("/v1/providers", headers=auth_headers).json()[0]["enabled"] is False


def test_crawl4ai_configuration_is_preserved(client, auth_headers):
    response = client.put(
        "/v1/providers/crawl4ai",
        headers=auth_headers,
        json={
            "api_key": "optional-token",
            "base_url": "https://crawl.example.com",
            "mode": "md",
        },
    )

    assert response.status_code == 200
    assert client.get("/v1/providers", headers=auth_headers).json()[0] == {
        "provider": "crawl4ai",
        "enabled": True,
        "base_url": "https://crawl.example.com",
        "mode": "md",
    }


def test_provider_endpoints_require_auth(client):
    assert client.get("/v1/providers").status_code == 401
