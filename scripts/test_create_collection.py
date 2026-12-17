
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(
    0,
    str(PROJECT_ROOT / "backend"),
)

from app.services.vector_store import (
    create_collection,
    get_collection_info,
)


print("Creating Qdrant collection...")

result = create_collection()

print("\nCreation result:")
print(result)

print("\nVerifying collection...")

info = get_collection_info()

print(info)

assert result["success"] is True
assert info["collection_name"] == "enterprise_documents"

print("\nCollection creation test: PASSED!")
