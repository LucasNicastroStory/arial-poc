"""LocalDocumentStore: content-addressed files on a volume (research R5)."""

from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path

from arial.application.ports import StoredFile

_SAFE_NAME = re.compile(r"^[A-Za-z0-9._-]+$")


class LocalDocumentStore:
    def __init__(self, root: Path) -> None:
        self._root = root

    def put(self, data: bytes) -> StoredFile:
        sha = hashlib.sha256(data).hexdigest()
        key = f"{sha[:2]}/{sha}.pdf"
        path = self._root / key
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp")
            tmp.write_bytes(data)
            os.replace(tmp, path)
        return StoredFile(sha256=sha, key=key, size=len(data))

    def get(self, key: str) -> bytes:
        return self._path(key).read_bytes()

    def cache_get(self, key: str, name: str) -> bytes | None:
        path = self._cache_path(key, name)
        return path.read_bytes() if path.exists() else None

    def cache_put(self, key: str, name: str, data: bytes) -> None:
        path = self._cache_path(key, name)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(data)
        os.replace(tmp, path)

    def _path(self, key: str) -> Path:
        path = (self._root / key).resolve()
        if self._root.resolve() not in path.parents:
            raise ValueError("invalid document key")
        return path

    def _cache_path(self, key: str, name: str) -> Path:
        if not _SAFE_NAME.match(name):
            raise ValueError("invalid cache name")
        return self._path(key).with_suffix("") / name
