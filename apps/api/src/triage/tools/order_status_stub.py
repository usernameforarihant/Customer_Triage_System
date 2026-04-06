"""Stub tool: deterministic order status for demos (replace with real integration)."""

from __future__ import annotations


def get_order_status_stub(order_id: str) -> dict:
    oid = (order_id or "").strip()
    if not oid:
        return {"ok": False, "error": "missing_order_id"}
    last = oid[-1] if oid else "0"
    status = "shipped" if last in "02468" else "processing"
    return {"ok": True, "order_id": oid, "status": status, "eta_days": 2 if status == "processing" else 0}
