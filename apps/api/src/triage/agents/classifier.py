from langchain_core.messages import HumanMessage, SystemMessage

from triage.agents.heuristics import heuristic_classify
from triage.agents.llm_factory import llm_enabled, triage_llm
from triage.schemas.agent_io import ClassifierOutput

_CLASSIFIER_SYSTEM = """You are a customer support classifier. Output JSON matching the schema.
Use one concise category label matching the customer's primary intent.
Categories should be like: Technical Issue, Refund, Billing, Shipping, Account Access,
Feature Request, Complaint, Trust & Safety, Other."""


async def classify_ticket(raw_message: str, channel: str | None) -> ClassifierOutput:
    if not llm_enabled():
        return heuristic_classify(raw_message)
    llm = triage_llm().with_structured_output(ClassifierOutput)
    human = f"Channel: {channel or 'unknown'}\n\nMessage:\n{raw_message}"
    try:
        out = await llm.ainvoke(
            [SystemMessage(content=_CLASSIFIER_SYSTEM), HumanMessage(content=human)]
        )
        return out
    except Exception:
        return heuristic_classify(raw_message)
