"""FastAPI application. Every route lives under /api/v1."""

from __future__ import annotations

from fastapi import FastAPI

from arial.api import problems
from arial.api.routes import (
    alerts,
    audit,
    default_cases,
    documents,
    health,
    intake_queue,
    intakes,
    loans,
    outreach,
    system,
    users,
)
from arial.config import get_settings

API_PREFIX = "/api/v1"


def create_app() -> FastAPI:
    settings = get_settings()  # fail fast on invalid configuration (FR-014)
    app = FastAPI(
        title="ARIAL API",
        version=settings.app_version,
        openapi_url=f"{API_PREFIX}/openapi.json",
        docs_url=f"{API_PREFIX}/docs",
        redoc_url=None,
    )
    problems.install(app)
    for module in (
        health,
        system,
        users,
        intake_queue,
        intakes,
        documents,
        loans,
        alerts,
        outreach,
        default_cases,
        audit,
    ):
        app.include_router(module.router, prefix=API_PREFIX)
    return app


app = create_app()
