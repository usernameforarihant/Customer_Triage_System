def routing_accuracy(predicted_teams: list[str], gold_teams: list[str]) -> float:
    if not gold_teams:
        return 0.0
    return sum(int(p == g) for p, g in zip(predicted_teams, gold_teams, strict=True)) / len(gold_teams)
