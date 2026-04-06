from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from triage.db.models import AgentRun, Feedback, KnowledgeChunk, Ticket, TicketEvent, TriageResult


async def create_ticket(session: AsyncSession, raw_message: str, channel: str | None) -> Ticket:
    t = Ticket(raw_message=raw_message, channel=channel)
    session.add(t)
    await session.flush()
    session.add(
        TicketEvent(ticket_id=t.id, event_type="created", payload={"channel": channel}),
    )
    return t


async def get_ticket(session: AsyncSession, ticket_id: uuid.UUID) -> Ticket | None:
    q = (
        select(Ticket)
        .where(Ticket.id == ticket_id)
        .options(
            selectinload(Ticket.triage_results),
            selectinload(Ticket.events),
        )
    )
    r = await session.execute(q)
    return r.scalar_one_or_none()


async def list_tickets(session: AsyncSession, limit: int = 50, offset: int = 0) -> list[Ticket]:
    q = (
        select(Ticket)
        .order_by(Ticket.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    r = await session.execute(q)
    return list(r.scalars().all())


async def count_tickets(session: AsyncSession) -> int:
    r = await session.execute(select(func.count()).select_from(Ticket))
    return int(r.scalar_one())


async def append_event(
    session: AsyncSession,
    ticket_id: uuid.UUID,
    event_type: str,
    payload: dict[str, Any] | None = None,
) -> None:
    session.add(TicketEvent(ticket_id=ticket_id, event_type=event_type, payload=payload))


async def save_agent_run(
    session: AsyncSession,
    ticket_id: uuid.UUID,
    agent_name: str,
    input_json: dict[str, Any] | None,
    output_json: dict[str, Any] | None,
    latency_ms: int | None,
    token_usage_json: dict[str, Any] | None,
    run_id: str | None,
    trace_id: str | None,
    error: str | None = None,
) -> AgentRun:
    ar = AgentRun(
        ticket_id=ticket_id,
        agent_name=agent_name,
        input_json=input_json,
        output_json=output_json,
        latency_ms=latency_ms,
        token_usage_json=token_usage_json,
        run_id=run_id,
        trace_id=trace_id,
        error=error,
    )
    session.add(ar)
    await session.flush()
    return ar


async def save_triage_result(
    session: AsyncSession,
    ticket_id: uuid.UUID,
    category: str,
    priority: str,
    team: str,
    entities: dict[str, Any],
    draft_reply: str | None,
    internal_notes: str | None,
    citation_chunk_ids: list[str] | None,
    model_versions: dict[str, Any] | None,
    run_id: str | None,
    trace_id: str | None,
) -> TriageResult:
    tr = TriageResult(
        ticket_id=ticket_id,
        category=category,
        priority=priority,
        team=team,
        entities=entities,
        draft_reply=draft_reply,
        internal_notes=internal_notes,
        citation_chunk_ids=citation_chunk_ids,
        model_versions=model_versions,
        run_id=run_id,
        trace_id=trace_id,
    )
    session.add(tr)
    await session.flush()
    return tr


async def save_feedback(
    session: AsyncSession,
    ticket_id: uuid.UUID,
    corrections: dict[str, Any] | None,
    rating: str | None,
    notes: str | None,
    triage_result_id: uuid.UUID | None,
    agent_run_id: str | None,
) -> Feedback:
    fb = Feedback(
        ticket_id=ticket_id,
        corrections=corrections,
        rating=rating,
        notes=notes,
        triage_result_id=triage_result_id,
        agent_run_id=agent_run_id,
    )
    session.add(fb)
    await session.flush()
    return fb


async def vector_search_chunks(
    session: AsyncSession,
    embedding: list[float],
    top_k: int,
) -> list[KnowledgeChunk]:
    # cosine distance: <-> operator
    stmt = (
        select(KnowledgeChunk)
        .order_by(KnowledgeChunk.embedding.cosine_distance(embedding))
        .limit(top_k)
    )
    r = await session.execute(stmt)
    return list(r.scalars().all())
