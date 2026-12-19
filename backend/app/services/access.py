"""Single source of truth for document access rules.

Two access levels exist:

* ``company``    - visible to every authenticated employee.
* ``department`` - visible only to members of ``department_id`` and Admins.

Anything else (for example legacy documents uploaded before access levels
existed) is treated as *restricted*: only an Admin can see it until an Admin
assigns an access level. This "fail closed" rule prevents accidental leaks.
"""

ACCESS_COMPANY = "company"
ACCESS_DEPARTMENT = "department"
VALID_ACCESS_LEVELS = {ACCESS_COMPANY, ACCESS_DEPARTMENT}


def user_is_admin(user) -> bool:
    role = getattr(user, "role", None)
    name = getattr(role, "name", None)
    return isinstance(name, str) and name.lower() == "admin"


def valid_department_id(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def document_visible(metadata: dict | None, department_id, is_admin: bool) -> bool:
    """Return True if a user may see a document with this metadata."""
    if is_admin:
        return True

    metadata = metadata or {}
    level = metadata.get("access_level")

    if level == ACCESS_COMPANY:
        return True

    if level == ACCESS_DEPARTMENT:
        return (
            valid_department_id(department_id)
            and metadata.get("department_id") == department_id
        )

    return False  # legacy / unknown -> admin only
