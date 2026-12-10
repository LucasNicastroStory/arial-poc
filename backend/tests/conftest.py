"""Shared test fixtures.

* `model_host_guard` (autouse): resolving a model provider's host fails the test (FR-011).
* `db_url` / `db_engine`: a fresh schema on ARIAL_TEST_DATABASE_URL, built once per session by
  running the real Alembic migrations. Tests that need the database are skipped, with a reason,
  when that variable is unset (unit runs on a laptop without `make demo`).
"""

from __future__ import annotations

import argparse
import os
import socket
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, text

BACKEND = Path(__file__).resolve().parent.parent
REPO = BACKEND.parent

# Hosts a live model call would use. Recorded mode must never touch them.
MODEL_HOST_SUFFIXES = (
    "generativelanguage.googleapis.com",
    "aiplatform.googleapis.com",
    "api.openai.com",
    "api.anthropic.com",
)


class ModelHostBlockedError(RuntimeError):
    """Raised when code under test tries to reach a model provider."""


@pytest.fixture(autouse=True)
def model_host_guard(monkeypatch: pytest.MonkeyPatch) -> None:
    real_getaddrinfo = socket.getaddrinfo

    def guarded(host: Any, *args: Any, **kwargs: Any) -> Any:
        name = host.decode() if isinstance(host, bytes) else str(host or "")
        if any(name == s or name.endswith("." + s) for s in MODEL_HOST_SUFFIXES):
            raise ModelHostBlockedError(f"Test tried to reach model host {name!r} (FR-011).")
        return real_getaddrinfo(host, *args, **kwargs)

    monkeypatch.setattr(socket, "getaddrinfo", guarded)


def alembic_config(url: str) -> Config:
    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND / "migrations"))
    cfg.cmd_opts = argparse.Namespace(x=[f"url={url}"])
    return cfg


@pytest.fixture(scope="session")
def db_url() -> str:
    url = os.environ.get("ARIAL_TEST_DATABASE_URL")
    if not url:
        pytest.skip("ARIAL_TEST_DATABASE_URL is not set; start the database with `make demo`.")
    return url


@pytest.fixture(scope="session")
def db_engine(db_url: str) -> Iterator[Engine]:
    engine = create_engine(db_url, future=True)
    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
        conn.execute(text("CREATE SCHEMA public"))
    command.upgrade(alembic_config(db_url), "head")
    yield engine
    engine.dispose()


@pytest.fixture(scope="session")
def repo_root() -> Path:
    return REPO
