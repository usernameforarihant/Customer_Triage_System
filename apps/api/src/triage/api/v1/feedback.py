from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from triage.core.security import verify_api_key
from triage.db import repo
from triage.db.session import get_db

router = APIRouter(dependencies=[Depends(verify_api_key)])


class FeedbackBody(BaseModel):
    ticket_id: uuid.UUID
    triage_result_id: uuid.UUID | None = None
    agent_run_id: str | None = None
    corrections: dict | None = None
    rating: str | None = Field(default=None, max_length=32)
    notes: str | None = Field(default=None, max_length=20_000)


@router.post("/feedback", response_model=dict)
async def submit_feedback(body: FeedbackBody, session: AsyncSession = Depends(get_db)) -> dict:
    t = await repo.get_ticket(session, body.ticket_id)
    if not t:
        raise HTTPException(status_code=404, detail="Ticket not found")
    fb = await repo.save_feedback(
        session,
        body.ticket_id,
        body.corrections,
        body.rating,
        body.notes,
        body.triage_result_id,
        body.agent_run_id,
    )
    await repo.append_event(session, body.ticket_id, "feedback", {"feedback_id": str(fb.id)})
    return {"id": str(fb.id), "ticket_id": str(body.ticket_id)}
