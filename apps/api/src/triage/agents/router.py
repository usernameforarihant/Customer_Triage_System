from langchain_core.messages import HumanMessage, SystemMessage

from triage.agents.heuristics import heuristic_router
from triage.agents.llm_factory import llm_enabled, triage_llm
from triage.schemas.agent_io import EntityExtractorOutput, RouterOutput

_ROUTER_SYSTEM = """Suggest routing for a support ticket. Teams: EngProduct, BillingOps, SupportL1, TrustSafety.
Return JSON matching the schema. Use queue like 'support' or 'billing'. Tags short and lowercase."""


async def route_ticket(
    raw_message: str,
    category: str,
    priority: str,
    entities: EntityExtractorOutput,
) -> RouterOutput:
    if not llm_enabled():
        return heuristic_router(category, priority)
    llm = triage_llm().with_structured_output(RouterOutput)
    human = (
        f"Category: {category}\nPriority: {priority}\n"
        f"Entities: order_id={entities.order_id}, product={entities.product}, "
        f"amount={entities.amount}\n\nMessage:\n{raw_message}"
    )
    try:
        return await llm.ainvoke([SystemMessage(content=_ROUTER_SYSTEM), HumanMessage(content=human)])
    except Exception:
        return heuristic_router(category, priority)
