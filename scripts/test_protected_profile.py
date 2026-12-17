
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

email = "registration_test_2dec15b0@example.com"
from getpass import getpass
password = getpass("Test account password: ")


try:
    # Obtain JWT
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )

    assert login.status_code == 200
    token = login.json()["access_token"]

    # Test 1: Valid token
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    print("Test 1: Valid Token")
    print("Status:", response.status_code)
    print("Profile:", response.json())

    assert response.status_code == 200
    assert response.json()["email"] == email
    assert response.json()["role"] == "employee"
    assert "hashed_password" not in response.json()
    print("Result: PASSED")

    # Test 2: Missing token
    response = client.get("/api/v1/auth/me")

    print("\nTest 2: Missing Token")
    print("Status:", response.status_code)

    assert response.status_code == 401
    print("Result: PASSED")

    # Test 3: Invalid token
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid.token.value"},
    )

    print("\nTest 3: Invalid Token")
    print("Status:", response.status_code)

    assert response.status_code == 401
    print("Result: PASSED")

    print("\nAll protected profile tests passed!")

finally:
    client.close()
