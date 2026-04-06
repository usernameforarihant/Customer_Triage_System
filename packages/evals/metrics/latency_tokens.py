def summarize_latency_ms(samples: list[float]) -> dict[str, float]:
    if not samples:
        return {"p50": 0.0, "p95": 0.0, "mean": 0.0}
    s = sorted(samples)
    import statistics

    def pct(p: float) -> float:
        i = int(round((len(s) - 1) * p))
        return float(s[i])

    return {"p50": pct(0.5), "p95": pct(0.95), "mean": float(statistics.mean(s))}
