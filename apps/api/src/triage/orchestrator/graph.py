from __future__ import annotations

import time
import uuid
from typing import Any, TypedDict

from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, StateGraph

from triage.agents.classifier import classify_ticket
from triage.agents.entities import extract_entities
from triage.agents.priority import prioritize_ticket
from triage.agents.responder import draft_response
from triage.agents.router import route_ticket
from triage.db import repo
from triage.orchestrator.policies import merge_router_team
from triage.retrieval.search import search_knowledge
from triage.schemas.agent_io import EntityExtractorOutput, RetrievedChunk


class GraphState(TypedDict, total=False):
    ticket_id: str
    raw_message: str
    channel: str | None
    trace_id: str
    run_id: str
    classifier: dict[str, Any]
    priority: dict[str, Any]
    entities: dict[str, Any]
    router: dict[str, Any]
    merged_team: str
    chunks: list[dict[str, Any]]
    response: dict[str, Any]


async def _persist(
    config: RunnableConfig,
    agent_name: str,
    input_json: dict[str, Any] | None,
    output_json: dict[str, Any] | None,
    t0: float,
    error: str | None = None,
) -> None:
    conf = config.get("configurable") or {}
    session = conf["session"]
    ticket_id = uuid.UUID(conf["ticket_id"])
    trace_id = conf.get("trace_id")
    run_id = conf.get("run_id")
    ms = int((time.perf_counter() - t0) * 1000)
    await repo.save_agent_run(
        session,
        ticket_id,
        agent_name,
        input_json,
        output_json,
        ms,
        None,
        run_id,
        trace_id,
        error,
    )


async def classifier_node(state: GraphState, config: RunnableConfig) -> dict[str, Any]:
    t0 = time.perf_counter()
    inp = {"raw_message": state["raw_message"], "channel": state.get("channel")}
    out = await classify_ticket(state["raw_message"], state.get("channel"))
    await _persist(config, "classifier", inp, out.model_dump(), t0)
    return {"classifier": out.model_dump()}


async def priority_node(state: GraphState, config: RunnableConfig) -> dict[str, Any]:
    t0 = time.perf_counter()
    cat = state["classifier"]["category"]
    inp = {"category": cat}
    out = await prioritize_ticket(state["raw_message"], cat)
    await _persist(config, "priority", inp, out.model_dump(), t0)
    return {"priority": out.model_dump()}


async def entities_node(state: GraphState, config: RunnableConfig) -> dict[str, Any]:
    t0 = time.perf_counter()
    out = await extract_entities(state["raw_message"])
    await _persist(config, "entities", {}, out.model_dump(), t0)
    return {"entities": out.model_dump()}


async def router_node(state: GraphState, config: RunnableConfig) -> dict[str, Any]:
    t0 = time.perf_counter()
    cat = state["classifier"]["category"]
    pri = state["priority"]["priority"]
    ents = EntityExtractorOutput.model_validate(state["entities"])
    rout = await route_ticket(state["raw_message"], cat, pri, ents)
    merged = merge_router_team(cat, pri, rout.team, rout.override_confidence)
    out_payload = rout.model_dump()
    await _persist(
        config,
        "router",
        {"category": cat, "priority": pri},
        {**out_payload, "merged_team": merged},
        t0,
    )
    return {"router": out_payload, "merged_team": merged}


async def retrieve_node(state: GraphState, config: RunnableConfig) -> dict[str, Any]:
    t0 = time.perf_counter()
    conf = config.get("configurable") or {}
    session = conf["session"]
    ents = EntityExtractorOutput.model_validate(state["entities"])
    q = state["raw_message"]
    if ents.product:
        q = f"{q}\nproduct:{ents.product}"
    if ents.order_id:
        q = f"{q}\norder_id:{ents.order_id}"
    try:
        chunks = await search_knowledge(session, q)
        out = [c.model_dump() for c in chunks]
        await _persist(config, "retrieval", {"query": q}, {"chunk_count": len(out)}, t0)
        return {"chunks": out}
    except Exception as e:
        await _persist(config, "retrieval", {"query": q}, None, t0, str(e))
        return {"chunks": []}


async def responder_node(state: GraphState, config: RunnableConfig) -> dict[str, Any]:
    t0 = time.perf_counter()
    cat = state["classifier"]["category"]
    pri = state["priority"]["priority"]
    team = state["merged_team"]
    ents = EntityExtractorOutput.model_validate(state["entities"])
    chunks = [RetrievedChunk.model_validate(c) for c in state.get("chunks") or []]
    out = await draft_response(state["raw_message"], cat, pri, team, ents, chunks)
    await _persist(config, "responder", {"chunks": len(chunks)}, out.model_dump(), t0)
    return {"response": out.model_dump()}


def build_graph():
    workflow = StateGraph(GraphState)
    workflow.add_node("classifier", classifier_node)
    workflow.add_node("priority", priority_node)
    workflow.add_node("entities", entities_node)
    workflow.add_node("router", router_node)
    workflow.add_node("retrieve", retrieve_node)
    workflow.add_node("responder", responder_node)
    workflow.set_entry_point("classifier")
    workflow.add_edge("classifier", "priority")
    workflow.add_edge("priority", "entities")
    workflow.add_edge("entities", "router")
    workflow.add_edge("router", "retrieve")
    workflow.add_edge("retrieve", "responder")
    workflow.add_edge("responder", END)
    return workflow.compile()


graph_app = build_graph()
