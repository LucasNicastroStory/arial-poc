"""Document files and page images (FR-107; 03 section 9: documents are readable by all roles)."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import Response

from arial.adapters.db.models import Document, User
from arial.api.deps import ContainerDep, SessionDep, require
from arial.application.errors import NotFound
from arial.application.permissions import Action

router = APIRouter(tags=["documents"])
Reader = Annotated[User, Depends(require(Action.LOAN_READ))]


def _doc(session: SessionDep, document_id: uuid.UUID) -> Document:
    doc = session.get(Document, document_id)
    if doc is None:
        raise NotFound("No such document.")
    return doc


@router.get("/documents/{document_id}/file", response_class=Response)
def file(document_id: uuid.UUID, _: Reader, session: SessionDep, c: ContainerDep) -> Response:
    doc = _doc(session, document_id)
    return Response(
        c.documents.get(doc.storage_key),
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{doc.filename}"'},
    )


@router.get("/documents/{document_id}/pages/{page}", response_class=Response)
def page(
    document_id: uuid.UUID, page: int, _: Reader, session: SessionDep, c: ContainerDep
) -> Response:
    doc = _doc(session, document_id)
    if not 1 <= page <= doc.page_count:
        raise NotFound("No such page.")
    name = f"page-{page}.png"
    png = c.documents.cache_get(doc.storage_key, name)
    if png is None:
        png = c.pages.render_png(c.documents.get(doc.storage_key), page)
        c.documents.cache_put(doc.storage_key, name, png)
    return Response(
        png, media_type="image/png", headers={"Cache-Control": "private, max-age=86400"}
    )
