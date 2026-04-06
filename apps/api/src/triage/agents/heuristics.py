from __future__ import annotations

import re

from triage.schemas.agent_io import (
    ClassifierOutput,
    EntityExtractorOutput,
    PriorityOutput,
    RouterOutput,
)


def heuristic_classify(message: str) -> ClassifierOutput:
    m = message.lower()
    if any(x in m for x in ("refund", "money back", "charge")):
        return ClassifierOutput(category="Refund", confidence=0.65, rationale_short="refund keywords")
    if any(x in m for x in ("not turning on", "not charging", "broken", "error", "issue")):
        return ClassifierOutput(
            category="Technical Issue", confidence=0.6, rationale_short="technical symptom keywords"
        )
    if any(x in m for x in ("password", "login", "account locked", "access")):
        return ClassifierOutput(
            category="Account Access", confidence=0.55, rationale_short="account/access keywords"
        )
    return ClassifierOutput(category="Other", confidence=0.4, rationale_short="default bucket")


def heuristic_priority(message: str, category: str) -> PriorityOutput:
    m = message.lower()
    if any(x in m for x in ("urgent", "critical", "outage", "cannot work", "production down")):
        return PriorityOutput(priority="P0", reason_codes=["urgency_language"], sla_minutes=15, escalate=True)
    if category in {"Trust & Safety", "Abuse"}:
        return PriorityOutput(priority="P1", reason_codes=["trust_safety"], sla_minutes=60, escalate=True)
    if "refund" in m and any(x in m for x in ("large", "1000", "expensive")):
        return PriorityOutput(priority="P2", reason_codes=["refund_risk"], sla_minutes=240, escalate=False)
    return PriorityOutput(priority="P3", reason_codes=["routine"], sla_minutes=1440, escalate=False)


_ORDER_RE = re.compile(r"\b(?:order|ord)[\s#:-]*([A-Z0-9-]{6,})\b", re.I)
_NUM_ORDER = re.compile(r"\b\d{6,12}\b")


def heuristic_entities(message: str) -> EntityExtractorOutput:
    order_id = None
    for pat in (_ORDER_RE, _NUM_ORDER):
        match = pat.search(message)
        if match:
            order_id = match.group(1) if pat is _ORDER_RE else match.group(0)
            break
    product = None
    if "{" in message and "product_purchased" in message:
        inner = re.search(r"\{product_purchased\}", message)
        if inner:
            product = None
    # crude product: capitalized phrase after "my"
    mp = re.search(r"\bmy\s+([A-Za-z0-9][A-Za-z0-9\s\-]{2,40})\b", message)
    if mp:
        product = mp.group(1).strip()
    return EntityExtractorOutput(order_id=order_id, product=product)


def heuristic_router(category: str, priority: str) -> RouterOutput:
    return RouterOutput(
        team="SupportL1",
        queue=f"{priority}-{category[:12]}",
        tags=[category, priority],
        suggested_override=None,
        override_confidence=None,
    )


def heuristic_reply(message: str, category: str, priority: str, team: str) -> str:
    return (
        f"Thanks for reaching out. We've logged your request as **{category}** "
        f"with priority **{priority}** and routed it to **{team}**. "
        f"A specialist will follow up shortly. Reference summary: "
        f'"{message[:160].strip()}..."'
    )
