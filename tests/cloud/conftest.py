import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import create_engine

from trawl_cloud.app import create_app
from trawl_cloud.crypto import LocalKeyManager


@pytest.fixture
def engine():
    return create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )


@pytest.fixture
def key_manager():
    return LocalKeyManager(Fernet.generate_key())


@pytest.fixture
def client(engine, key_manager):
    return TestClient(create_app(engine, key_manager))
