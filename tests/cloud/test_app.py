from cryptography.fernet import Fernet

from trawl_cloud import app as app_module


def test_healthz(client):
    response = client.get("/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_run_cloud_uses_configured_database_and_key(monkeypatch):
    calls = {}
    monkeypatch.setenv("TRAWL_CLOUD_DB", "sqlite://")
    monkeypatch.setenv("TRAWL_CLOUD_MASTER_KEY", Fernet.generate_key().decode())
    monkeypatch.setattr(
        app_module.uvicorn,
        "run",
        lambda app, host, port: calls.update({"app": app, "host": host, "port": port}),
    )

    app_module.run_cloud(host="127.0.0.2", port=9000)

    assert calls["app"].title == "trawl control plane"
    assert calls["host"] == "127.0.0.2"
    assert calls["port"] == 9000
