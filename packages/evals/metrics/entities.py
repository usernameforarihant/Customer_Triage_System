def entity_scores(
    pred_products: list[str | None],
    gold_products: list[str | None],
    pred_orders: list[str | None],
    gold_orders: list[str | None],
) -> dict[str, float]:
    n = len(gold_products)
    prod_hits = 0
    order_hits = 0
    order_total = 0
    for pp, gp, po, go in zip(pred_products, gold_products, pred_orders, gold_orders, strict=True):
        if gp and str(gp).strip():
            g = gp.strip().lower()
            if pp and (g in pp.lower() or pp.lower() in g):
                prod_hits += 1
        if go and str(go).strip():
            order_total += 1
            if po and str(go).strip() == str(po).strip():
                order_hits += 1
    return {
        "product_partial": prod_hits / n if n else 0.0,
        "order_exact_when_labeled": order_hits / order_total if order_total else 1.0,
    }
