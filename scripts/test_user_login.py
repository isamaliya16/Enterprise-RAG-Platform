
from getpass import getpass

from fastapi.testclient import TestClient

from app.main import app
from app.services.security import decode_access_token


client = TestClient(app)

email = "registration_test_2dec15b0@example.com"
password = getpass("Enter test account password: ")

try:
    # Test 1: Successful login
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )

    print("Test 1: Successful Login")
    print("Status:", response.status_code)

    assert response.status_code == 200

    data = response.json()
    token = data["access_token"]

    assert data["token_type"] == "bearer"
    assert data["expires_in"] == 1800

    print("Token generated:", bool(token))
    print("Token expiration:", data["expires_in"], "seconds")
    print("Result: PASSED")

    # Test 2: Decode and verify JWT
    payload = decode_access_token(token)

    print("\nTest 2: JWT Verification")
    assert payload is not None
    assert payload["type"] == "access"

    print("Token valid:", True)
    print("User ID:", payload["sub"])
    print("Result: PASSED")

    # Test 3: Wrong password
    wrong_response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "WrongPassword123!"},
    )

    print("\nTest 3: Wrong Password")
    print("Status:", wrong_response.status_code)

    assert wrong_response.status_code == 401
    print("Result: PASSED")

    # Test 4: Unknown email
    unknown_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "unknown_user@example.com",
            "password": password,
        },
    )

    print("\nTest 4: Unknown Email")
    print("Status:", unknown_response.status_code)

    assert unknown_response.status_code == 401
    print("Result: PASSED")

    print("\nAll login tests passed!")

finally:
    client.close()
