
from sqlalchemy import select

from app.database.connection import SessionLocal
from app.models import User, Department


USER_EMAIL = "registration_test_2dec15b0@example.com"
DEPARTMENT_NAME = "IT"


def assign_department():
    with SessionLocal() as session:
        with session.begin():
            user = session.scalar(
                select(User).where(User.email == USER_EMAIL)
            )

            if user is None:
                raise RuntimeError("User not found.")

            department = session.scalar(
                select(Department).where(
                    Department.name == DEPARTMENT_NAME
                )
            )

            if department is None:
                raise RuntimeError("Department not found.")

            user.department = department

    print("Department assigned successfully.")


if __name__ == "__main__":
    assign_department()
