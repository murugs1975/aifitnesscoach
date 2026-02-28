"""Storage abstraction layer — local filesystem and GCS backends.

The ingestion pipeline uses StorageBackend to read CSV files.
Locally it uses the filesystem; in production it streams from GCS.
"""

import csv
import io
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Iterator


class StorageBackend(ABC):
    """Abstract interface for CSV file access — local or cloud."""

    @abstractmethod
    def list_dirs(self, base_path: str) -> list[str]:
        """List subdirectory names under base_path."""
        ...

    @abstractmethod
    def list_files(self, dir_path: str, pattern: str = "*.csv") -> list[str]:
        """List file names matching pattern in dir_path."""
        ...

    @abstractmethod
    def file_exists(self, file_path: str) -> bool:
        """Check if a file exists."""
        ...

    @abstractmethod
    def open_csv(self, file_path: str) -> Iterator[dict]:
        """Stream CSV rows as dicts (csv.DictReader compatible)."""
        ...

    @abstractmethod
    def join_path(self, *parts: str) -> str:
        """Join path segments (filesystem or GCS URI)."""
        ...


class LocalStorage(StorageBackend):
    """Local filesystem implementation."""

    def list_dirs(self, base_path: str) -> list[str]:
        p = Path(base_path)
        if not p.exists():
            return []
        return sorted([d.name for d in p.iterdir() if d.is_dir()])

    def list_files(self, dir_path: str, pattern: str = "*.csv") -> list[str]:
        p = Path(dir_path)
        if not p.exists():
            return []
        return sorted([f.name for f in p.glob(pattern) if f.is_file()])

    def file_exists(self, file_path: str) -> bool:
        return Path(file_path).is_file()

    def open_csv(self, file_path: str) -> Iterator[dict]:
        with open(file_path, "r", encoding="utf-8-sig") as f:
            yield from csv.DictReader(f)

    def join_path(self, *parts: str) -> str:
        return str(Path(*parts))


class GCSStorage(StorageBackend):
    """Google Cloud Storage implementation — streams CSVs without temp files."""

    def __init__(self, bucket_name: str):
        from google.cloud import storage
        self.client = storage.Client()
        self.bucket = self.client.bucket(bucket_name)

    def list_dirs(self, prefix: str) -> list[str]:
        if prefix:
            prefix = prefix.rstrip("/") + "/"
        blobs = self.client.list_blobs(self.bucket, prefix=prefix, delimiter="/")
        list(blobs)  # must consume iterator to populate prefixes
        return sorted([p.rstrip("/").split("/")[-1] for p in blobs.prefixes])

    def list_files(self, dir_path: str, pattern: str = "*.csv") -> list[str]:
        import fnmatch
        prefix = (dir_path.rstrip("/") + "/") if dir_path else ""
        blobs = self.client.list_blobs(self.bucket, prefix=prefix)
        return sorted([
            b.name.split("/")[-1] for b in blobs
            if fnmatch.fnmatch(b.name.split("/")[-1], pattern)
        ])

    def file_exists(self, file_path: str) -> bool:
        return self.bucket.blob(file_path).exists()

    def open_csv(self, file_path: str) -> Iterator[dict]:
        blob = self.bucket.blob(file_path)
        content = blob.download_as_text(encoding="utf-8-sig")
        yield from csv.DictReader(io.StringIO(content))

    def join_path(self, *parts: str) -> str:
        return "/".join(p.strip("/") for p in parts if p)


def get_storage_backend(storage_type: str, base_path: str) -> StorageBackend:
    """Factory: return the right storage backend based on source config."""
    if storage_type == "local":
        return LocalStorage()
    elif storage_type == "gcs":
        # base_path format: "gs://bucket-name/prefix" or "bucket-name/prefix"
        clean = base_path.replace("gs://", "")
        bucket_name = clean.split("/")[0]
        return GCSStorage(bucket_name)
    else:
        raise ValueError(f"Unsupported storage type: {storage_type}")
