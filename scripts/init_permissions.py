from sqlalchemy import select

from app.database.base import Base
from app.database.connection import engine, SessionLocal
from app.models import Role, Permission


PERMISSIONS = {
    "user:manage": "Create, update and manage users",
    "role:manage": "Manage roles and role permissions",
    "department:manage": "Manage company departments",
    "document:upload": "Upload enterprise documents",
    "document:read": "Read authorized enterprise documents",
    "document:delete": "Delete authorized enterprise documents",
    "audit:read": "View system audit logs",
    "chat:use": "Use the enterprise AI chat system",
}


ROLE_PERMISSIONS = {
    "admin": list(PERMISSIONS.keys()),

    "manager": [
        "document:upload",
        "document:read",
        "document:delete",
        "chat:use",
    ],

    "employee": [
        "document:read",
        "chat:use",
    ],
}


def initialize_permissions():
    # Create any missing tables
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as session:
        with session.begin():

            # Create missing permissions
            for name, description in PERMISSIONS.items():
                permission = session.scalar(
                    select(Permission).where(
                        Permission.name == name
                    )
                )

                if permission is None:
                    session.add(
                        Permission(
                            name=name,
                            description=description,
                        )
                    )

            session.flush()

            # Assign permissions to roles
            for role_name, permission_names in ROLE_PERMISSIONS.items():

                role = session.scalar(
                    select(Role).where(Role.name == role_name)
                )

                if role is None:
                    raise RuntimeError(
                        f"Required role '{role_name}' does not exist."
                    )

                for permission_name in permission_names:
                    permission = session.scalar(
                        select(Permission).where(
                            Permission.name == permission_name
                        )
                    )

                    if permission not in role.permissions:
                        role.permissions.append(permission)

    print("Permission initialization completed.")
    print("Permissions:", len(PERMISSIONS))
    print("Roles configured:", len(ROLE_PERMISSIONS))


if __name__ == "__main__":
    initialize_permissions()
    engine.dispose()