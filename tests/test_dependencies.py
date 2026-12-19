
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from app.api.dependencies import (
    get_current_user,
    require_permission,
)
from app.services.security import create_access_token


class FakeDB:
    def __init__(self, user):
        self.user = user

    def scalar(self, query):
        return self.user


def make_user(user_id=1, active=True):
    return SimpleNamespace(
        id=user_id,
        is_active=active,
        role=SimpleNamespace(
            name="employee",
            permissions=[
                SimpleNamespace(name="document:read"),
                SimpleNamespace(name="chat:use"),
            ],
        ),
    )


def test_valid_token_authenticates_user():
    user = make_user()
    token = create_access_token(user.id)

    credentials = HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials=token,
    )

    result = get_current_user(
        credentials=credentials,
        db=FakeDB(user),
    )

    assert result.id == user.id


def test_missing_credentials_rejected():
    with pytest.raises(HTTPException) as exc:
        get_current_user(
            credentials=None,
            db=FakeDB(None),
        )

    assert exc.value.status_code == 401


def test_invalid_token_rejected():
    credentials = HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials="invalid.token",
    )

    with pytest.raises(HTTPException) as exc:
        get_current_user(
            credentials=credentials,
            db=FakeDB(None),
        )

    assert exc.value.status_code == 401


def test_inactive_user_rejected():
    user = make_user(active=False)

    credentials = HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials=create_access_token(user.id),
    )

    with pytest.raises(HTTPException) as exc:
        get_current_user(
            credentials=credentials,
            db=FakeDB(user),
        )

    assert exc.value.status_code == 401


def test_user_with_permission_allowed():
    user = make_user()

    checker = require_permission("document:read")

    result = checker(current_user=user)

    assert result is user


def test_user_without_permission_blocked():
    user = make_user()

    checker = require_permission("document:delete")

    with pytest.raises(HTTPException) as exc:
        checker(current_user=user)

    assert exc.value.status_code == 403


def test_user_without_role_blocked():
    user = SimpleNamespace(role=None)

    checker = require_permission("document:read")

    with pytest.raises(HTTPException) as exc:
        checker(current_user=user)

    assert exc.value.status_code == 403
