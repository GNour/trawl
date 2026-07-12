import pytest
from cryptography.fernet import Fernet

from trawl_cloud.crypto import LocalKeyManager, key_manager_from_env


def test_roundtrip():
    manager = LocalKeyManager(Fernet.generate_key())

    ciphertext = manager.encrypt("provider-secret")

    assert ciphertext != "provider-secret"
    assert manager.decrypt(ciphertext) == "provider-secret"


def test_ciphertext_is_not_deterministic():
    manager = LocalKeyManager(Fernet.generate_key())

    assert manager.encrypt("provider-secret") != manager.encrypt("provider-secret")


def test_key_manager_from_env_requires_key(monkeypatch):
    monkeypatch.delenv("TRAWL_CLOUD_MASTER_KEY", raising=False)

    with pytest.raises(RuntimeError, match="TRAWL_CLOUD_MASTER_KEY"):
        key_manager_from_env()


def test_key_manager_from_env_reads_key(monkeypatch):
    key = Fernet.generate_key().decode()
    monkeypatch.setenv("TRAWL_CLOUD_MASTER_KEY", key)

    manager = key_manager_from_env()

    assert manager.decrypt(manager.encrypt("provider-secret")) == "provider-secret"
