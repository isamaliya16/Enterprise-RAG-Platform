from sqlalchemy import select

from app.database.base import Base
from app.database.connection import engine, SessionLocal
from app.models import User, Role


def initialize_database():
    # Create tables if they do not already exist.
    Base.metadata.create_all(bind=engine)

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

    print("Database tables created successfully!")
    print("Default roles initialized successfully.")


if __name__ == "__main__":
    initialize_database()
    engine.dispose()
