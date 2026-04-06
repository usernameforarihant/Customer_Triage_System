from langchain_core.messages import HumanMessage, SystemMessage

from triage.agents.heuristics import heuristic_reply
from triage.agents.llm_factory import llm_enabled, triage_llm
from triage.schemas.agent_io import EntityExtractorOutput, ResponseOutput, RetrievedChunk

_RESPONDER_SYSTEM = """You draft customer support replies. Rules:
- Be concise, empathetic, professional.
- Only cite facts supported by the KNOWLEDGE CONTEXT or ENTITY facts; if unsure, ask a clarifying question.
- Include brief internal notes separately in JSON (internal_notes).
- Populate citations with chunk_id from context lines that start with [chunk_id=...]."""


def _format_context(chunks: list[RetrievedChunk]) -> str:
    lines = []
    for c in chunks:
        lines.append(f"[chunk_id={c.id}] ({c.source_doc}) {c.text}")
    return "\n\n".join(lines) if lines else "(no knowledge context retrieved)"


async def draft_response(
    raw_message: str,
    category: str,
    priority: str,
    team: str,
    entities: EntityExtractorOutput,
    chunks: list[RetrievedChunk],
) -> ResponseOutput:
    if not llm_enabled():
        text = heuristic_reply(raw_message, category, priority, team)
        return ResponseOutput(customer_reply=text, internal_notes="Heuristic reply (LLM off).")
    llm = triage_llm(for_response=True).with_structured_output(ResponseOutput)
    ctx = _format_context(chunks)
    human = (
        f"Category: {category}\nPriority: {priority}\nTeam: {team}\n"
        f"Entities: order_id={entities.order_id}, product={entities.product}, amount={entities.amount}\n\n"
        f"KNOWLEDGE CONTEXT:\n{ctx}\n\nCUSTOMER MESSAGE:\n{raw_message}"
    )
    try:
        return await llm.ainvoke(
            [SystemMessage(content=_RESPONDER_SYSTEM), HumanMessage(content=human)]
        )
    except Exception:
        text = heuristic_reply(raw_message, category, priority, team)
        return ResponseOutput(
            customer_reply=text,
            internal_notes="Fallback after LLM error.",
        )
