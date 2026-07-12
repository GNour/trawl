def test_routing_defaults_empty(client, auth_headers):
    response = client.get("/v1/routing", headers=auth_headers)

    assert response.status_code == 200
    assert response.json() == {"order": []}


def test_set_and_get_routing(client, auth_headers):
    response = client.put("/v1/routing", headers=auth_headers, json={"order": ["exa", "firecrawl"]})

    assert response.status_code == 200
    assert client.get("/v1/routing", headers=auth_headers).json() == {"order": ["exa", "firecrawl"]}


def test_routing_upsert(client, auth_headers):
    client.put("/v1/routing", headers=auth_headers, json={"order": ["exa"]})
    client.put("/v1/routing", headers=auth_headers, json={"order": ["firecrawl", "exa"]})

    assert client.get("/v1/routing", headers=auth_headers).json() == {"order": ["firecrawl", "exa"]}
