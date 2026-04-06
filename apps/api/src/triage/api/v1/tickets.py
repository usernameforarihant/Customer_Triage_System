from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from triage.core.logging import trace_id_var
from triage.core.security import verify_api_key
from triage.db import repo
from triage.db.session import get_db
from triage.orchestrator.runner import new_run_id, run_triage_graph

router = APIRouter(dependencies=[Depends(verify_api_key)])


class CreateTicketBody(BaseModel):
    message: str = Field(min_length=1, max_length=50_000)
    channel: str | None = Field(default=None, max_length=64)


class TicketOut(BaseModel):
    id: str
    raw_message: str
    channel: str | None
    status: str
    created_at: str | None = None


class TriageOut(BaseModel):
    triage_result_id: str
    category: str
    priority: str
    team: str
    entities: dict
    draft_reply: str | None
    internal_notes: str | None
    citations: list
    chunks: list
    trace_id: str | None
    run_id: str


@router.post("", response_model=TicketOut)
async def create_ticket(body: CreateTicketBody, session: AsyncSession = Depends(get_db)) -> TicketOut:
    t = await repo.create_ticket(session, body.message, body.channel)
    await session.flush()
    return TicketOut(
        id=str(t.id),
        raw_message=t.raw_message,
        channel=t.channel,
        status=t.status,
        created_at=t.created_at.isoformat() if t.created_at else None,
    )


@router.get("", response_model=list[TicketOut])
async def list_tickets(
    session: AsyncSession = Depends(get_db),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[TicketOut]:
    rows = await repo.list_tickets(session, limit=limit, offset=offset)
    return [
        TicketOut(
            id=str(r.id),
            raw_message=r.raw_message,
            channel=r.channel,
            status=r.status,
            created_at=r.created_at.isoformat() if r.created_at else None,
        )
        for r in rows
    ]


@router.get("/{ticket_id}", response_model=dict)
async def get_ticket_detail(ticket_id: uuid.UUID, session: AsyncSession = Depends(get_db)) -> dict:
    t = await repo.get_ticket(session, ticket_id)
    if not t:
        raise HTTPException(status_code=404, detail="Ticket not found")
    latest = max(t.triage_results, key=lambda x: x.created_at) if t.triage_results else None
    events = [
        {"id": str(e.id), "event_type": e.event_type, "payload": e.payload, "created_at": e.created_at.isoformat()}
        for e in sorted(t.events, key=lambda x: x.created_at)
    ]
    triage_payload = None
    if latest:
        triage_payload = {
            "id": str(latest.id),
            "category": latest.category,
            "priority": latest.priority,
            "team": latest.team,
            "entities": latest.entities,
            "draft_reply": latest.draft_reply,
            "internal_notes": latest.internal_notes,
            "citation_chunk_ids": latest.citation_chunk_ids,
            "run_id": latest.run_id,
            "trace_id": latest.trace_id,
            "created_at": latest.created_at.isoformat() if latest.created_at else None,
        }
    return {
        "ticket": {
            "id": str(t.id),
            "raw_message": t.raw_message,
            "channel": t.channel,
            "status": t.status,
            "created_at": t.created_at.isoformat() if t.created_at else None,
        },
        "latest_triage": triage_payload,
        "events": events,
    }


@router.post("/{ticket_id}/triage", response_model=TriageOut)
async def triage_ticket(ticket_id: uuid.UUID, session: AsyncSession = Depends(get_db)) -> TriageOut:
    t = await repo.get_ticket(session, ticket_id)
    if not t:
        raise HTTPException(status_code=404, detail="Ticket not found")
    trace_id = trace_id_var.get() or ""
    run_id = new_run_id()
    result = await run_triage_graph(session, t, trace_id=trace_id, run_id=run_id)
    return TriageOut(**result)
