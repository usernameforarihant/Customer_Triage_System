from langchain_core.messages import HumanMessage, SystemMessage

from triage.agents.heuristics import heuristic_entities
from triage.agents.llm_factory import llm_enabled, triage_llm
from triage.schemas.agent_io import EntityExtractorOutput

_ENTITY_SYSTEM = """Extract entities from support messages. Return JSON only via schema.
If a field is unknown, use null. For amount, use a number only if clearly a money amount."""


async def extract_entities(raw_message: str) -> EntityExtractorOutput:
    base = heuristic_entities(raw_message)
    if not llm_enabled():
        return base
    llm = triage_llm().with_structured_output(EntityExtractorOutput)
    human = raw_message
    try:
        out = await llm.ainvoke(
            [SystemMessage(content=_ENTITY_SYSTEM), HumanMessage(content=human)]
        )
        if base.order_id and not out.order_id:
            out.order_id = base.order_id
        if base.product and not out.product:
            out.product = base.product
        return out
    except Exception:
        return base
