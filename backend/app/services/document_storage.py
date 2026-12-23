import os
from pathlib import Path
from functools import lru_cache


class StorageError(RuntimeError):
    pass


def validate_key(key: str) -> str:
    if not key or Path(key).name != key or key in {".", ".."} or "\\" in key:
        raise ValueError("Invalid document object key.")
    return key


class LocalDocumentStorage:
    def __init__(self, root: Path):
        self.root = root

    def put(self, key: str, content: bytes):
        self.root.mkdir(parents=True, exist_ok=True)
        with (self.root / validate_key(key)).open("xb") as output:
            output.write(content)

    def exists(self, key: str) -> bool:
        return (self.root / validate_key(key)).is_file()

    def delete(self, key: str):
        (self.root / validate_key(key)).unlink(missing_ok=True)


class R2DocumentStorage:
    def __init__(self, client, bucket: str, errors=()):
        self.client = client
        self.bucket = bucket
        self.errors = errors

    def put(self, key: str, content: bytes):
        try:
            self.client.put_object(Bucket=self.bucket, Key=validate_key(key), Body=content, IfNoneMatch="*")
        except self.errors as exc:
            raise StorageError("Could not store the document.") from exc

    def exists(self, key: str) -> bool:
        try:
            self.client.head_object(Bucket=self.bucket, Key=validate_key(key))
            return True
        except self.errors as exc:
            if getattr(exc, "response", {}).get("ResponseMetadata", {}).get("HTTPStatusCode") == 404:
                return False
            raise StorageError("Could not check the document.") from exc

    def delete(self, key: str):
        try:
            self.client.delete_object(Bucket=self.bucket, Key=validate_key(key))
        except self.errors as exc:
            raise StorageError("Could not remove the document.") from exc


@lru_cache(maxsize=1)
def get_document_storage(local_root: Path | None = None):
    backend = os.getenv("DOCUMENT_STORAGE_BACKEND", "local")
    if backend == "local":
        return LocalDocumentStorage(local_root or Path(__file__).resolve().parents[1] / "storage")
    if backend != "r2":
        raise StorageError("Unsupported document storage backend.")

    import boto3
    from botocore.exceptions import BotoCoreError, ClientError

    names = ("R2_ENDPOINT_URL", "R2_BUCKET_NAME", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY")
    if not all(os.getenv(name) for name in names):
        raise StorageError("R2 storage configuration is incomplete.")
    client = boto3.client(
        "s3", endpoint_url=os.environ["R2_ENDPOINT_URL"], region_name="auto",
        aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"],
    )
    return R2DocumentStorage(client, os.environ["R2_BUCKET_NAME"], (BotoCoreError, ClientError))
