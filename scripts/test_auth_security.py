
from datetime import datetime, timedelta, timezone

import jwt

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.main import app
from app.database.connection import SessionLocal
from app.models import User
from app.services.security import JWT_SECRET_KEY, JWT_ALGORITHM


client = TestClient(app)
email = "registration_test_2dec15b0@example.com"

from getpass import getpass
password = getpass("Test account password: ")


try:
    # Login and obtain a valid token
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200
    valid_token = login.json()["access_token"]

    # Test 1: Expired JWT
    past = datetime.now(timezone.utc) - timedelta(minutes=5)

    expired_token = jwt.encode(
        {
            "sub": "1",
            "type": "access",
            "iat": past - timedelta(minutes=5),
            "exp": past,
        },
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )

    print("Test 1: Expired Token")
    print("Status:", response.status_code)
    assert response.status_code == 401
    print("Result: PASSED")

    # Test 2: Inactive user
    with SessionLocal() as db:
        user = db.scalar(
            select(User).where(User.email == email)
        )
        assert user is not None
        user.is_active = False
        db.commit()

    try:
        response = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {valid_token}"},
        )

        print("\nTest 2: Inactive User")
        print("Status:", response.status_code)
        assert response.status_code == 401
        print("Result: PASSED")

    finally:
        # Restore test account
        with SessionLocal() as db:
            user = db.scalar(
                select(User).where(User.email == email)
            )
            if user is not None:
                user.is_active = True
                db.commit()

    print("\nAll authentication security tests passed!")

finally:
    client.close()
