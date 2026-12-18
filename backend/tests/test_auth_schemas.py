import pytest
from pydantic import ValidationError

from app.schemas.auth import RegisterRequest, LoginRequest


def test_register_valid_data():
    user = RegisterRequest(
        full_name="Ayush Isamaliya",
        email="ayush@example.com",
        password="TestPassword123!",
    )

    assert user.full_name == "Ayush Isamaliya"
    assert user.email == "ayush@example.com"


def test_register_trims_full_name():
    user = RegisterRequest(
        full_name="  Test User  ",
        email="test@example.com",
        password="TestPassword123!",
    )

    assert user.full_name == "Test User"


def test_register_normalizes_email():
    user = RegisterRequest(
        full_name="Test User",
        email="TEST@EXAMPLE.COM",
        password="TestPassword123!",
    )

    assert user.email == "test@example.com"


def test_register_rejects_short_name():
    with pytest.raises(ValidationError):
        RegisterRequest(
            full_name=" A ",
            email="test@example.com",
            password="TestPassword123!",
        )


def test_register_rejects_invalid_email():
    with pytest.raises(ValidationError):
        RegisterRequest(
            full_name="Test User",
            email="invalid-email",
            password="TestPassword123!",
        )


def test_register_rejects_short_password():
    with pytest.raises(ValidationError):
        RegisterRequest(
            full_name="Test User",
            email="test@example.com",
            password="123",
        )


def test_login_normalizes_email():
    user = LoginRequest(
        email="TEST@EXAMPLE.COM",
        password="password123",
    )

    assert user.email == "test@example.com"


def test_login_rejects_empty_password():
    with pytest.raises(ValidationError):
        LoginRequest(
            email="test@example.com",
            password="",
        )
