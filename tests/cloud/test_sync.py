def test_sync_returns_decrypted_config_end_to_end(client, auth_headers):
    client.put(
        "/v1/providers/exa", headers=auth_headers, json={"api_key": "exa-key", "enabled": True}
    )
    client.put(
        "/v1/providers/crawl4ai",
        headers=auth_headers,
        json={
            "api_key": "crawl-token",
            "enabled": False,
            "base_url": "https://crawl.example.com",
            "mode": "md",
        },
    )
    client.put("/v1/routing", headers=auth_headers, json={"order": ["exa", "crawl4ai"]})

    response = client.get("/v1/sync", headers=auth_headers)

    assert response.status_code == 200
    assert response.json() == {
        "providers": [
            {
                "provider": "crawl4ai",
                "api_key": "crawl-token",
                "enabled": False,
                "base_url": "https://crawl.example.com",
                "mode": "md",
            },
            {
                "provider": "exa",
                "api_key": "exa-key",
                "enabled": True,
                "base_url": None,
                "mode": "crawl",
            },
        ],
        "routing": {"order": ["exa", "crawl4ai"]},
    }


def test_sync_requires_auth(client):
    assert client.get("/v1/sync").status_code == 401
