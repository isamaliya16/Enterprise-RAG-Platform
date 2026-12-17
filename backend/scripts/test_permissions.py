
from fastapi import HTTPException

from app.database.connection import SessionLocal
from app.models import User
from app.api.dependencies import require_permission


def test_permission(user, permission_name):
    checker = require_permission(permission_name)

    try:
        result = checker(current_user=user)
        print(f"PASS: {user.role.name} -> {permission_name}: ALLOWED")
        return True

    except HTTPException as exc:
        if exc.status_code == 403:
            print(f"PASS: {user.role.name} -> {permission_name}: BLOCKED")
            return False
        raise


def main():
    with SessionLocal() as db:
        users = db.query(User).join(User.role).all()

        if not users:
            raise RuntimeError("No users found. Register test users first.")

        for user in users:
            print(f"\nTesting user: {user.email} ({user.role.name})")

            if user.role.name == "admin":
                assert test_permission(user, "user:manage") is True
                assert test_permission(user, "audit:read") is True

            elif user.role.name == "manager":
                assert test_permission(user, "document:upload") is True
                assert test_permission(user, "user:manage") is False

            elif user.role.name == "employee":
                assert test_permission(user, "document:read") is True
                assert test_permission(user, "document:delete") is False

        print("\nAll permission tests completed successfully.")


if __name__ == "__main__":
    main()
