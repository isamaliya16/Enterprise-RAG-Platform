from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.base import Base
from app.database.connection import engine, SessionLocal
from app.models import Permission, Role


DEFAULT_PERMISSIONS = {
    "user:manage": "Create, update and manage users",
    "role:manage": "Manage roles and role permissions",
    "department:manage": "Manage company departments",
    "document:upload": "Upload enterprise documents",
    "document:read": "Read authorized enterprise documents",
    "document:delete": "Delete authorized enterprise documents",
    "audit:read": "View system audit logs",
    "chat:use": "Use the enterprise AI chat system",
}

DEFAULT_ROLE_PERMISSIONS = {
    "admin": list(DEFAULT_PERMISSIONS),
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


def ensure_default_permissions(session: Session) -> list[Permission]:
    """Create missing permissions and seed defaults without overriding choices."""
    created_permissions = []
    permissions = {}

    for name, description in DEFAULT_PERMISSIONS.items():
        permission = session.scalar(
            select(Permission).where(Permission.name == name)
        )
        if permission is None:
            permission = Permission(name=name, description=description)
            session.add(permission)
            created_permissions.append(permission)
        permissions[name] = permission

    session.flush()

    roles = {
        role.name: role
        for role in session.scalars(select(Role)).all()
    }
    created_names = {permission.name for permission in created_permissions}

    for role_name, permission_names in DEFAULT_ROLE_PERMISSIONS.items():
        role = roles.get(role_name)
        if role is None:
            raise RuntimeError(f"Required role '{role_name}' does not exist.")

        if not role.permissions:
            role.permissions.extend(
                permissions[name] for name in permission_names
            )
        else:
            role.permissions.extend(
                permissions[name]
                for name in permission_names
                if name in created_names
            )

    return created_permissions


def initialize_database():
    # Create tables if they do not already exist.
    # The document catalog is managed by the explicit SQL migration.
    Base.metadata.create_all(
        bind=engine,
        tables=[table for table in Base.metadata.sorted_tables if table.name != "documents"],
    )

    # Insert default roles.
    default_roles = {
        "admin": "Administrator with full system access",
        "manager": "Manager with department-level access",
        "employee": "Regular employee access",
    }

    with SessionLocal() as session:
        with session.begin():
            for role_name, description in default_roles.items():
                existing_role = session.scalar(
                    select(Role).where(Role.name == role_name)
                )

                if existing_role is None:
                    session.add(
                        Role(
                            name=role_name,
                            description=description,
                        )
                    )
            session.flush()
            ensure_default_permissions(session)

    print("Database tables created successfully!")
    print("Default roles initialized successfully.")


if __name__ == "__main__":
    initialize_database()
    engine.dispose()
