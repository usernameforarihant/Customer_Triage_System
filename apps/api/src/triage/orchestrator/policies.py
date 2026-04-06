"""Deterministic routing rules: category (+ priority hints) -> team."""

from __future__ import annotations

# Deterministic category -> team map (dataset + common labels).
CATEGORY_TO_TEAM: dict[str, str] = {
    "Technical Issue": "EngProduct",
    "Refund": "BillingOps",
    "Billing": "BillingOps",
    "Shipping": "SupportL1",
    "Account Access": "SupportL1",
    "Account": "SupportL1",
    "Product Question": "SupportL1",
    "Feature Request": "EngProduct",
    "Complaint": "SupportL1",
    "Trust & Safety": "TrustSafety",
    "Abuse": "TrustSafety",
    "Other": "SupportL1",
}


def default_team_for_category(category: str) -> str:
    return CATEGORY_TO_TEAM.get(category.strip(), "SupportL1")


def merge_router_team(
    category: str,
    priority: str,
    llm_team: str | None,
    llm_override_confidence: float | None,
) -> str:
    base = default_team_for_category(category)
    if priority == "P0":
        base = "EngProduct" if category == "Technical Issue" else base
    if (
        llm_team
        and llm_override_confidence is not None
        and llm_override_confidence >= 0.85
        and llm_team in {"EngProduct", "BillingOps", "SupportL1", "TrustSafety"}
    ):
        return llm_team
    return base


def priority_escalation_policy(priority: str, category: str) -> bool:
    return priority in {"P0", "P1"} or category in {"Trust & Safety", "Abuse"}
