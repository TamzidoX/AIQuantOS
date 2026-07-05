"""Authentication, authorization, and security utilities."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import base64
import hashlib
import hmac
import os
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt

from trading_platform.core.config import Settings


@dataclass(frozen=True, slots=True)
class TokenPayload:
    """JWT token payload."""

    sub: str
    exp: datetime
    role: str = "trader"


class TokenService:
    """Create and validate JWT access tokens for authenticated sessions."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def create_access_token(self, subject: str, role: str = "trader") -> str:
        """Create a signed JWT access token with an expiration timestamp."""
        expiry = datetime.now(UTC) + timedelta(
            minutes=self._settings.jwt_access_token_expire_minutes
        )
        payload = {
            "sub": subject,
            "role": role,
            "exp": int(expiry.timestamp()),
            "iat": int(datetime.now(UTC).timestamp()),
        }
        return jwt.encode(payload, self._settings.jwt_secret_key, algorithm=self._settings.jwt_algorithm)

    def decode_access_token(self, token: str) -> dict[str, Any]:
        """Decode and validate a JWT access token."""
        return jwt.decode(token, self._settings.jwt_secret_key, algorithms=[self._settings.jwt_algorithm])


def hash_password(password: str) -> str:
    """Hash a password for storage using PBKDF2-HMAC-SHA256."""
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
    return "pbkdf2_sha256$100000$" + base64.urlsafe_b64encode(salt).decode("utf-8") + "$" + base64.urlsafe_b64encode(digest).decode("utf-8")


def verify_password(password: str, encoded_hash: str) -> bool:
    """Verify a plain password against a stored PBKDF2 hash."""
    try:
        algorithm, iterations_str, salt_b64, digest_b64 = encoded_hash.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        iterations = int(iterations_str)
        salt = base64.urlsafe_b64decode(salt_b64.encode("utf-8"))
        expected_digest = base64.urlsafe_b64decode(digest_b64.encode("utf-8"))
    except Exception:
        return False

    computed = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return hmac.compare_digest(computed, expected_digest)


def _secret_key(settings: Settings) -> bytes:
    return hashlib.sha256(settings.jwt_secret_key.encode("utf-8")).digest()


def encrypt_secret(value: str, settings: Settings) -> str:
    """Encrypt a short secret with a key derived from the server JWT secret.

    This keeps broker credentials out of API responses and logs while allowing
    server-side reconnect. Production deployments should rotate JWT_SECRET_KEY
    through a secret manager and re-encrypt stored credentials during rotation.
    """
    nonce = os.urandom(16)
    key = _secret_key(settings)
    stream = hashlib.pbkdf2_hmac("sha256", key, nonce, 100_000, dklen=len(value.encode("utf-8")))
    ciphertext = bytes(a ^ b for a, b in zip(value.encode("utf-8"), stream, strict=False))
    signature = hmac.new(key, nonce + ciphertext, hashlib.sha256).digest()
    return base64.urlsafe_b64encode(nonce + signature + ciphertext).decode("utf-8")


def decrypt_secret(encoded: str, settings: Settings) -> str:
    """Decrypt a secret produced by encrypt_secret."""
    raw = base64.urlsafe_b64decode(encoded.encode("utf-8"))
    nonce = raw[:16]
    signature = raw[16:48]
    ciphertext = raw[48:]
    key = _secret_key(settings)
    expected = hmac.new(key, nonce + ciphertext, hashlib.sha256).digest()
    if not hmac.compare_digest(signature, expected):
        raise ValueError("Secret signature verification failed")
    stream = hashlib.pbkdf2_hmac("sha256", key, nonce, 100_000, dklen=len(ciphertext))
    plaintext = bytes(a ^ b for a, b in zip(ciphertext, stream, strict=False))
    return plaintext.decode("utf-8")
