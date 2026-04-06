from triage.orchestrator.policies import default_team_for_category, merge_router_team


def test_default_team_refund() -> None:
    assert default_team_for_category("Refund") == "BillingOps"


def test_default_team_technical() -> None:
    assert default_team_for_category("Technical Issue") == "EngProduct"


def test_merge_respects_policy_when_llm_unsure() -> None:
    team = merge_router_team("Refund", "P3", "EngProduct", 0.2)
    assert team == "BillingOps"


def test_merge_allows_high_confidence_override() -> None:
    team = merge_router_team("Refund", "P3", "BillingOps", 0.9)
    assert team == "BillingOps"
