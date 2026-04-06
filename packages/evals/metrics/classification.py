def accuracy(predictions: list[str], gold: list[str]) -> float:
    if not gold:
        return 0.0
    return sum(int(p == g) for p, g in zip(predictions, gold, strict=True)) / len(gold)


def per_class_recall(predictions: list[str], gold: list[str]) -> dict[str, float]:
    classes = sorted(set(gold))
    out: dict[str, float] = {}
    for c in classes:
        idx = [i for i, g in enumerate(gold) if g == c]
        if not idx:
            out[c] = 0.0
            continue
        correct = sum(1 for i in idx if predictions[i] == c)
        out[c] = correct / len(idx)
    return out
