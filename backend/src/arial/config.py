"""Application settings (FR-014) with the local-mail guard (FR-013, Constitution VII)."""

from __future__ import annotations

import datetime as dt
from functools import lru_cache
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

LOCAL_MAIL_HOSTS = frozenset({"mailpit", "localhost", "127.0.0.1"})


class Settings(BaseSettings):
    """Every value comes from the environment. Invalid values stop the service at start-up."""

    model_config = SettingsConfigDict(env_file=None, extra="ignore", frozen=True)

    arial_env: Literal["demo", "dev", "test", "prod"] = "demo"
    arial_demo_mode: bool = True
    arial_as_of_date: dt.date = dt.date(2026, 12, 15)
    arial_llm_mode: Literal["recorded", "live"] = "recorded"
    arial_lender_name: str = "Demo Commercial Bank, N.A."
    database_url: str = "postgresql+psycopg://arial:arial-demo-only@db:5432/arial"
    smtp_host: str = "mailpit"
    smtp_port: int = Field(default=1025, ge=1, le=65535)
    mailpit_url: str = "http://mailpit:8025"
    app_version: str = "0.4.0"
    # Live model mode (ARIAL_LLM_MODE=live) only. Recorded mode ignores it.
    arial_model: str = "gemini-2.5-pro"
    # Where uploaded PDFs and rendered page images are kept (Docker volume in Compose).
    arial_document_dir: str = "/data/documents"
    # Seed folder (copied into the image; repo seed/ when running locally).
    arial_seed_dir: str | None = None

    @model_validator(mode="after")
    def _mail_must_stay_local(self) -> Settings:
        if self.arial_env in {"demo", "dev"} and self.smtp_host not in LOCAL_MAIL_HOSTS:
            msg = (
                f"SMTP_HOST={self.smtp_host!r} is not the local mail catcher. In {self.arial_env} "
                f"mode ARIAL only sends to {sorted(LOCAL_MAIL_HOSTS)} (Constitution VII)."
            )
            raise ValueError(msg)
        if self.arial_env == "prod" and self.arial_demo_mode:
            raise ValueError("ARIAL_DEMO_MODE must be off when ARIAL_ENV=prod.")
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
