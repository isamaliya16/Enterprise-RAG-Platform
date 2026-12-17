
from uuid import uuid4
from secrets import token_urlsafe

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.database.connection import SessionLocal
from app.models import User
from app.services.security import verify_password


client = TestClient(app)

# Generate unique test credentials for every run
email = f"registration_test_{uuid4().hex[:8]}@example.com"
password = token_urlsafe(24)

payload = {
    "full_name": "Registration Test",
    "email": email,
    "password": password,
}

try:
    # Test 1: Register a new user
    response = client.post("/api/v1/auth/register", json=payload)

    print("Test 1: User Registration")
    print("Status:", response.status_code)

    assert response.status_code == 201
    data = response.json()

    assert data["email"] == email
    assert data["role"] == "employee"
    assert "hashed_password" not in data
    assert "password" not in data

    print("Result: PASSED")

    # Test 2: Reject duplicate email
    duplicate_response = client.post(
        "/api/v1/auth/register",
        json=payload,
    )

    print("\nTest 2: Duplicate Email")
    print("Status:", duplicate_response.status_code)

    assert duplicate_response.status_code == 409
    print("Result: PASSED")

    # Test 3: Verify password is hashed in PostgreSQL
    with SessionLocal() as db:
        user = db.scalar(
            select(User).where(User.email == email)
        )

        assert user is not None
        assert user.hashed_password != password
        assert verify_password(password, user.hashed_password)

    print("\nTest 3: Password Hashing")
    print("Password stored as hash: True")
    print("Password verification: True")
    print("Result: PASSED")

    print("\nAll registration tests passed!")

finally:
    client.close()
