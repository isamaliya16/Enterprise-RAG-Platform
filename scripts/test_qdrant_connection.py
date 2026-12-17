
from qdrant_client import QdrantClient

QDRANT_URL = "http://localhost:6333"

print("Connecting to Qdrant...")

client = QdrantClient(url=QDRANT_URL)

# Verify server connection
collections = client.get_collections()

print("\nQdrant connection successful!")
print("Server URL:", QDRANT_URL)

print("\nExisting collections:")

if collections.collections:
    for collection in collections.collections:
        print("-", collection.name)
else:
    print("No collections found. This is expected for a new database.")

# Verify client connection
assert client.get_collections() is not None

print("\nQdrant connection test: PASSED")

client.close()
