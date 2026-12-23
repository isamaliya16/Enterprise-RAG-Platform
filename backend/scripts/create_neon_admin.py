from getpass import getpass
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.models import User, Role
from app.services.security import hash_password


def main():
    database_url = getpass("Neon connection string (hidden): ").strip()
    if not database_url:
        raise ValueError("Database URL is required.")

    full_name = input("Admin full name: ").strip()
    email = input("Admin email: ").strip().lower()
    password = getpass("Admin password (hidden): ")
    confirm = getpass("Confirm admin password (hidden): ")

    if not full_name or not email:
        raise ValueError("Name and email are required.")

    if len(password) < 12:
        raise ValueError("Use a password with at least 12 characters.")

    if password != confirm:
        raise ValueError("Passwords do not match.")

    engine = create_engine(database_url, pool_pre_ping=True)
    SessionLocal = sessionmaker(bind=engine)

    try:
        with SessionLocal() as session:
            with session.begin():
                existing = session.scalar(
                    select(User).where(User.email == email)
                )
                if existing:
                    raise ValueError("This email is already registered.")

                admin_role = session.scalar(
                    select(Role).where(Role.name == "admin")
                )
                if admin_role is None:
                    raise ValueError("Admin role does not exist in Neon.")

                admin = User(
                    full_name=full_name,
                    email=email,
                    hashed_password=hash_password(password),
                    role_id=admin_role.id,
                    department_id=None,
                    is_active=True,
                )

                session.add(admin)
                session.flush()

                print("\nADMIN ACCOUNT CREATED")
                print("User ID:", admin.id)
                print("Email:", admin.email)
                print("Role: admin")
                print("Active:", admin.is_active)

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
