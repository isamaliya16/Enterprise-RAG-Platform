from getpass import getpass
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.models import Role, Permission, Department


DEPARTMENTS = {
    "Finance": "Finance, accounting and budgeting",
    "HR": "Human Resources and employee management",
    "IT": "Information Technology and engineering",
    "Sales": "Sales and customer relationships",
}

PERMISSIONS = {
    "chat:use": "Access the AI knowledge chatbot",
    "document:read": "View and search authorized documents",
    "document:upload": "Upload documents",
    "document:delete": "Delete documents",
    "user:manage": "Manage user accounts",
    "role:manage": "Manage roles and permissions",
    "department:manage": "Manage departments",
    "audit:read": "View audit logs",
}

ROLE_PERMISSIONS = {
    "admin": list(PERMISSIONS.keys()),
    "manager": [
        "chat:use",
        "document:read",
        "document:upload",
        "document:delete",
    ],
    "employee": [
        "chat:use",
        "document:read",
    ],
}


def main():
    database_url = getpass("Paste Neon connection string (hidden): ").strip()

    if not database_url:
        raise ValueError("Database connection string is required.")

    engine = create_engine(
        database_url,
        pool_pre_ping=True,
    )

    SessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    try:
        with SessionLocal() as session:
            with session.begin():
                roles = {
                    role.name: role
                    for role in session.scalars(select(Role)).all()
                }

                for role_name in ROLE_PERMISSIONS:
                    if role_name not in roles:
                        role = Role(
                            name=role_name,
                            description=f"{role_name.title()} access",
                        )
                        session.add(role)
                        roles[role_name] = role

                for name, description in DEPARTMENTS.items():
                    existing = session.scalar(
                        select(Department).where(Department.name == name)
                    )
                    if existing is None:
                        session.add(
                            Department(name=name, description=description)
                        )

                for name, description in PERMISSIONS.items():
                    existing = session.scalar(
                        select(Permission).where(Permission.name == name)
                    )
                    if existing is None:
                        session.add(
                            Permission(name=name, description=description)
                        )

                session.flush()

                permissions = {
                    permission.name: permission
                    for permission in session.scalars(
                        select(Permission)
                    ).all()
                }

                for role_name, permission_names in ROLE_PERMISSIONS.items():
                    role = roles[role_name]

                    for permission_name in permission_names:
                        permission = permissions[permission_name]

                        if permission not in role.permissions:
                            role.permissions.append(permission)

        print("\nNEON INITIALIZATION SUCCESSFUL")

        with SessionLocal() as session:
            for role in session.scalars(
                select(Role).order_by(Role.name)
            ).all():
                assigned = sorted(p.name for p in role.permissions)
                print(f"{role.name}: {assigned}")

            print("\nDepartments:", len(session.scalars(select(Department)).all()))
            print(
                "Permissions:",
                len(session.scalars(select(Permission)).all()),
            )

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
