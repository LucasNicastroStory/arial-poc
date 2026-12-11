"""Application errors. The API maps each to an RFC 9457 problem response."""

from __future__ import annotations


class AppError(Exception):
    status = 400
    slug = "bad-request"
    title = "Bad request"

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class NotFound(AppError):
    status, slug, title = 404, "not-found", "Not found"


class Conflict(AppError):
    status, slug, title = 409, "conflict", "Conflict"


class Invalid(AppError):
    status, slug, title = 422, "invalid", "Invalid request"


class Forbidden(AppError):
    status, slug, title = 403, "forbidden", "Not allowed for your role"


class Unauthenticated(AppError):
    status, slug, title = 401, "unauthenticated", "No acting user"


class ActivationBlocked(Conflict):
    slug, title = "activation-blocked", "Activation blocked"
