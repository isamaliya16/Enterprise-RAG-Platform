
from app.database.connection import SessionLocal
from app.models import Role


TESTS = {
    "admin": {
        "user:manage": True,
        "audit:read": True,
        "document:delete": True,
    },
    "manager": {
        "document:upload": True,
        "document:read": True,
        "user:manage": False,
    },
    "employee": {
        "document:read": True,
        "document:delete": False,
        "user:manage": False,
    },
}


def main():
    with SessionLocal() as db:
        roles = {
            role.name: role
            for role in db.query(Role).all()
        }

        for role_name, permission_tests in TESTS.items():
            role = roles.get(role_name)

            if role is None:
                raise RuntimeError(f"Missing role: {role_name}")

            actual_permissions = {
                permission.name
                for permission in role.permissions
            }

            print(f"\nTesting role: {role_name}")

            for permission, expected in permission_tests.items():
                actual = permission in actual_permissions

                assert actual == expected, (
                    f"{role_name}: {permission} expected {expected}, got {actual}"
                )

                result = "ALLOWED" if actual else "BLOCKED"
                print(f"PASS: {permission} -> {result}")

        print("\nAll three role permission tests passed.")


if __name__ == "__main__":
    main()
