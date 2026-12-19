"""Assign an access level to documents uploaded BEFORE access levels existed.

Why: such documents have no ``access_level``. For safety they are visible to
Admins only, so employees get "I could not find this information".

Nothing is deleted. Saved embeddings are re-used (no re-embedding): the script
updates the processed JSON record and re-upserts the same points into Qdrant
with the new access fields.

Usage (inside the backend container or venv):

    python -m scripts.migrate_document_access --scope company --dry-run
    python -m scripts.migrate_document_access --scope company
    python -m scripts.migrate_document_access --scope department --department-id 2

You must choose the scope explicitly; the script never guesses.
"""

import argparse
import json
import sys
from pathlib import Path

from sqlalchemy import select

from app.database.connection import SessionLocal, engine
from app.models import Department
from app.services.vector_store import create_collection, store_embeddings

PROCESSED_DIR = Path(__file__).resolve().parents[1] / "app" / "storage" / "processed"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--scope", required=True, choices=["company", "department"])
    parser.add_argument("--department-id", type=int)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    department_id = department_name = None

    if args.scope == "department":
        if not args.department_id:
            parser.error("--department-id is required with --scope department")

        with SessionLocal() as db:
            department = db.scalar(select(Department).where(Department.id == args.department_id))

        if department is None:
            print(f"Department {args.department_id} does not exist.")
            return 1

        department_id, department_name = department.id, department.name

    fields = {
        "access_level": args.scope,
        "department_id": department_id,
        "department_name": department_name,
    }

    targets = []

    for path in sorted(PROCESSED_DIR.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))

        if (data.get("metadata") or {}).get("access_level") in ("company", "department"):
            continue

        targets.append((path, data))

    print(f"{len(targets)} legacy document(s) without an access level.")

    for path, data in targets:
        print(f" - {data.get('original_filename')}  ({data.get('document_id')})")

    if args.dry_run or not targets:
        print("Dry run / nothing to do. No changes made.")
        engine.dispose()
        return 0

    create_collection()

    for path, data in targets:
        data.setdefault("metadata", {}).update(fields)

        for chunk in data.get("chunks", []):
            chunk.setdefault("metadata", {}).update(fields)

        temp = path.with_suffix(".json.tmp")
        temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        temp.replace(path)

        result = store_embeddings(data["chunks"])
        print(f"Updated {data.get('original_filename')}: {result['stored_points']} point(s).")

    print(f"Done. Access level set to '{args.scope}'" + (f" ({department_name})" if department_name else "") + ".")
    engine.dispose()
    return 0


if __name__ == "__main__":
    sys.exit(main())
