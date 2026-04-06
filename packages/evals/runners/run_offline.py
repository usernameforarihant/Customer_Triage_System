"""
Offline evaluation against data/processed/final_dataset.csv.

Usage (from repo root, after `pip install -e .`):
  python packages/evals/runners/run_offline.py --limit 200

Uses the same agent functions as the API (no DB). Respects TRIAGE_USE_LLM / OPENAI_API_KEY.
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import json
import time
from pathlib import Path

from packages.evals.metrics.classification import accuracy, per_class_recall
from packages.evals.metrics.entities import entity_scores
from packages.evals.metrics.latency_tokens import summarize_latency_ms
from packages.evals.metrics.routing import routing_accuracy

from triage.agents.classifier import classify_ticket
from triage.agents.entities import extract_entities
from triage.agents.priority import prioritize_ticket
from triage.agents.router import route_ticket
from triage.orchestrator.policies import default_team_for_category, merge_router_team


async def eval_row(message: str, channel: str | None):
    t0 = time.perf_counter()
    cls = await classify_ticket(message, channel)
    pr = await prioritize_ticket(message, cls.category)
    ent = await extract_entities(message)
    rout = await route_ticket(message, cls.category, pr.priority, ent)
    team = merge_router_team(cls.category, pr.priority, rout.team, rout.override_confidence)
    ms = (time.perf_counter() - t0) * 1000
    return cls, pr, ent, team, ms


def normalize_priority(p: str) -> str:
    p = (p or "").strip().upper()
    if p in {"P0", "P1", "P2", "P3"}:
        return p
    return p


async def main_async(limit: int, dataset: Path) -> int:
    rows: list[dict[str, str]] = []
    with dataset.open(newline="", encoding="utf-8") as f:
        for i, row in enumerate(csv.DictReader(f)):
            if i >= limit:
                break
            rows.append(row)

    gold_cat: list[str] = []
    gold_pri: list[str] = []
    gold_prod: list[str | None] = []
    gold_ord: list[str | None] = []
    gold_team: list[str] = []

    pred_cat: list[str] = []
    pred_pri: list[str] = []
    pred_prod: list[str | None] = []
    pred_ord: list[str | None] = []
    pred_team: list[str] = []
    latencies: list[float] = []

    for row in rows:
        msg = row.get("message") or ""
        ch = row.get("source") or None
        gold_cat.append(row.get("category") or "")
        gold_pri.append(normalize_priority(row.get("priority") or ""))
        gold_prod.append((row.get("product") or "").strip() or None)
        gold_ord.append((row.get("order_id") or "").strip() or None)
        gold_team.append(default_team_for_category(row.get("category") or ""))

        cls, pr, ent, team, ms = await eval_row(msg, ch)
        pred_cat.append(cls.category)
        pred_pri.append(pr.priority)
        pred_prod.append(ent.product)
        pred_ord.append(ent.order_id)
        pred_team.append(team)
        latencies.append(ms)

    rep = {
        "n": len(rows),
        "classification_accuracy": accuracy(pred_cat, gold_cat),
        "per_class_recall": per_class_recall(pred_cat, gold_cat),
        "priority_accuracy": accuracy(pred_pri, gold_pri),
        "routing_accuracy": routing_accuracy(pred_team, gold_team),
        "entities": entity_scores(pred_prod, gold_prod, pred_ord, gold_ord),
        "latency_ms": summarize_latency_ms(latencies),
    }
    out_dir = Path("packages/evals/reports")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "latest.json"
    out_path.write_text(json.dumps(rep, indent=2), encoding="utf-8")
    print(json.dumps(rep, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=200)
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path("data/processed/final_dataset.csv"),
    )
    args = parser.parse_args()
    return asyncio.run(main_async(args.limit, args.dataset))


if __name__ == "__main__":
    raise SystemExit(main())
