from langchain_core.messages import HumanMessage, SystemMessage

from triage.agents.heuristics import heuristic_priority
from triage.agents.llm_factory import llm_enabled, triage_llm
from triage.schemas.agent_io import PriorityOutput

_PRIORITY_SYSTEM = """Assign priority P0-P3 for support tickets.
P0: production down, severe outage, legal/safety emergency language.
P1: major revenue loss or widespread broken functionality.
P2: important but not immediate business impact.
P3: routine questions and low urgency.
Output JSON matching the schema; use exactly P0, P1, P2, or P3."""


async def prioritize_ticket(raw_message: str, category: str) -> PriorityOutput:
    if not llm_enabled():
        return heuristic_priority(raw_message, category)
    llm = triage_llm().with_structured_output(PriorityOutput)
    human = f"Category: {category}\n\nMessage:\n{raw_message}"
    try:
        out = await llm.ainvoke(
            [SystemMessage(content=_PRIORITY_SYSTEM), HumanMessage(content=human)]
        )
        if out.priority not in {"P0", "P1", "P2", "P3"}:
            return heuristic_priority(raw_message, category)
        return out
    except Exception:
        return heuristic_priority(raw_message, category)
