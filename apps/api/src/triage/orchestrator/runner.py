from __future__ import annotations

import uuid

from langchain_core.runnables import RunnableConfig
from sqlalchemy.ext.asyncio import AsyncSession

from triage.core.config import get_settings
from triage.db import repo
from triage.db.models import Ticket, TicketStatus
from triage.orchestrator.graph import GraphState, graph_app


async def run_triage_graph(
    session: AsyncSession,
    ticket: Ticket,
    trace_id: str,
    run_id: str,
) -> dict:
    settings = get_settings()
    initial: GraphState = {
        "ticket_id": str(ticket.id),
        "raw_message": ticket.raw_message,
        "channel": ticket.channel,
        "trace_id": trace_id,
        "run_id": run_id,
    }
    config = RunnableConfig(
        configurable={
            "session": session,
            "ticket_id": str(ticket.id),
            "trace_id": trace_id,
            "run_id": run_id,
        }
    )
    final = await graph_app.ainvoke(initial, config=config)

    cls = final["classifier"]
    pri = final["priority"]
    ents = final["entities"]
    resp = final["response"]
    merged_team = final["merged_team"]
    citations = resp.get("citations") or []
    citation_ids = [c.get("chunk_id") for c in citations if c.get("chunk_id")]

    tr = await repo.save_triage_result(
        session,
        ticket.id,
        category=cls["category"],
        priority=pri["priority"],
        team=merged_team,
        entities=ents,
        draft_reply=resp.get("customer_reply"),
        internal_notes=resp.get("internal_notes"),
        citation_chunk_ids=citation_ids,
        model_versions={
            "triage": settings.llm_model_triage,
            "response": settings.llm_model_response,
            "embedding": settings.embedding_model,
        },
        run_id=run_id,
        trace_id=trace_id,
    )
    ticket.status = TicketStatus.TRIAGED.value
    await repo.append_event(
        session,
        ticket.id,
        "triaged",
        {"triage_result_id": str(tr.id), "run_id": run_id},
    )
    await session.flush()
    return {
        "triage_result_id": str(tr.id),
        "category": cls["category"],
        "priority": pri["priority"],
        "team": merged_team,
        "entities": ents,
        "draft_reply": resp.get("customer_reply"),
        "internal_notes": resp.get("internal_notes"),
        "citations": citations,
        "chunks": final.get("chunks") or [],
        "trace_id": trace_id,
        "run_id": run_id,
    }


def new_run_id() -> str:
    return str(uuid.uuid4())
