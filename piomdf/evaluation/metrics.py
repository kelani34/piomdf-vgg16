"""Evaluation metrics helpers for PIOMDF binary classification outputs."""

from __future__ import annotations

from typing import Iterable, Protocol


class LabelledRow(Protocol):
    """Small row contract used by grouped metric calculations."""

    @property
    def label_value(self) -> int:
        ...


def accuracy(tp: int, tn: int, fp: int, fn: int) -> float:
    total = tp + tn + fp + fn
    return ((tp + tn) / total) if total else 0.0


def binary_metrics(y_true: Iterable[int], y_pred: Iterable[int]) -> dict[str, float]:
    """Compute standard binary classification metrics from integer labels."""
    pairs = list(zip(y_true, y_pred))
    tp = sum(1 for truth, pred in pairs if truth == 1 and pred == 1)
    tn = sum(1 for truth, pred in pairs if truth == 0 and pred == 0)
    fp = sum(1 for truth, pred in pairs if truth == 0 and pred == 1)
    fn = sum(1 for truth, pred in pairs if truth == 1 and pred == 0)
    total = tp + tn + fp + fn
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if precision + recall else 0.0
    return {
        "accuracy": (tp + tn) / total if total else 0.0,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "tp": float(tp),
        "tn": float(tn),
        "fp": float(fp),
        "fn": float(fn),
    }


def grouped_metrics(
    rows: list[LabelledRow],
    predictions: list[int],
    group_attrs: tuple[str, ...] = ("platform", "subtype"),
) -> dict[str, dict[str, float]]:
    """Compute binary metrics for the overall set and named row attributes."""
    groups: dict[str, tuple[list[int], list[int]]] = {
        "overall": ([row.label_value for row in rows], predictions),
    }
    for attr in group_attrs:
        for value in sorted({getattr(row, attr) for row in rows}):
            indexes = [index for index, row in enumerate(rows) if getattr(row, attr) == value]
            groups[f"{attr}:{value}"] = (
                [rows[index].label_value for index in indexes],
                [predictions[index] for index in indexes],
            )
    return {name: binary_metrics(truth, pred) for name, (truth, pred) in groups.items()}
