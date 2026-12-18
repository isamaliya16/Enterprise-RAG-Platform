
import jwt
from datetime import datetime, timedelta, timezone

from app.services import security


def test_password_hash_and_verify():
    password = "TestPassword123!"
    hashed = security.hash_password(password)

    assert hashed != password
    assert security.verify_password(password, hashed)
    assert not security.verify_password("WrongPassword", hashed)


def test_create_and_decode_access_token():
    token = security.create_access_token(123)

    payload = security.decode_access_token(token)

    assert payload is not None
    assert payload["sub"] == "123"
    assert payload["type"] == "access"


def test_invalid_token_is_rejected():
    payload = security.decode_access_token("invalid.token.value")

    assert payload is None


def test_expired_token_is_rejected():
    now = datetime.now(timezone.utc)

    expired_payload = {
        "sub": "123",
        "type": "access",
        "iat": now - timedelta(minutes=10),
        "exp": now - timedelta(minutes=5),
    }

    token = jwt.encode(
        expired_payload,
        security.JWT_SECRET_KEY,
        algorithm=security.JWT_ALGORITHM,
    )

    assert security.decode_access_token(token) is None


def test_wrong_token_type_is_rejected():
    now = datetime.now(timezone.utc)

    payload = {
        "sub": "123",
        "type": "refresh",
        "iat": now,
        "exp": now + timedelta(minutes=10),
    }

    token = jwt.encode(
        payload,
        security.JWT_SECRET_KEY,
        algorithm=security.JWT_ALGORITHM,
    )

    assert security.decode_access_token(token) is None
