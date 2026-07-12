from __future__ import annotations

import os
from abc import ABC, abstractmethod

from cryptography.fernet import Fernet


class KeyManager(ABC):
    """Boundary for provider-key encryption, replaceable with a cloud KMS."""

    @abstractmethod
    def encrypt(self, plaintext: str) -> str:
        """Encrypt plaintext for storage."""

    @abstractmethod
    def decrypt(self, ciphertext: str) -> str:
        """Decrypt ciphertext for an explicit server-side operation."""


class LocalKeyManager(KeyManager):
    """Fernet implementation used by the local development control plane."""

    def __init__(self, key: bytes) -> None:
        self._fernet = Fernet(key)

    def encrypt(self, plaintext: str) -> str:
        return self._fernet.encrypt(plaintext.encode()).decode()

    def decrypt(self, ciphertext: str) -> str:
        return self._fernet.decrypt(ciphertext.encode()).decode()


def key_manager_from_env() -> KeyManager:
    key = os.environ.get("TRAWL_CLOUD_MASTER_KEY")
    if not key:
        raise RuntimeError(
            "TRAWL_CLOUD_MASTER_KEY not set. Generate one with: "
            "python -c \"from cryptography.fernet import Fernet; "
            "print(Fernet.generate_key().decode())\""
        )
    return LocalKeyManager(key.encode())
