
from sqlalchemy import select

from app.database.connection import engine, SessionLocal
from app.models import Department


DEPARTMENTS = {
    "HR": "Human Resources and employee management",
    "IT": "Information Technology and engineering",
    "Finance": "Finance, accounting and budgeting",
    "Sales": "Sales and customer relationships",
}


def initialize_departments():
    with SessionLocal() as session:
        with session.begin():
            for name, description in DEPARTMENTS.items():
                existing = session.scalar(
                    select(Department).where(
                        Department.name == name
                    )
                )

                if existing is None:
                    session.add(
                        Department(
                            name=name,
                            description=description,
                        )
                    )

    print("Department initialization completed.")
    print("Departments configured:", len(DEPARTMENTS))


if __name__ == "__main__":
    initialize_departments()
    engine.dispose()
