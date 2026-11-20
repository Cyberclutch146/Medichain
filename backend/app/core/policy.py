"""The single authorization point (AGENTS.md §3.1): every read of a document goes through here."""

import uuid

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Document, User

NOT_FOUND = "Document not found"  # same answer for "missing" and "not yours": existence is never revealed


async def can_read(db: AsyncSession, actor: User, document: Document) -> tuple[bool, uuid.UUID | None]:
    """(allowed, consent_id). The patient reads their own records; consent-based access arrives in slice 3."""
    return document.patient_id == actor.id, None


async def readable_document(db: AsyncSession, actor: User, document_id: uuid.UUID) -> tuple[Document, uuid.UUID | None]:
    document = await db.get(Document, document_id)
    if document is None:
        raise HTTPException(404, NOT_FOUND)
    allowed, consent_id = await can_read(db, actor, document)
    if not allowed:
        raise HTTPException(404, NOT_FOUND)
    return document, consent_id
