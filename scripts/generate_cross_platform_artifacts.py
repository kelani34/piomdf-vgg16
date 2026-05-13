#!/usr/bin/env python3
"""Generate cross-platform validation tables and confusion matrices."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/piomdf-matplotlib")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import matplotlib.pyplot as plt
import pandas as pd

try:
    import seaborn as sns
except ImportError:
    sns = None

from piomdf.evaluation.cross_platform import PROTOCOL_LABELS, PROTOCOLS, protocol_label


def percent(value: float) -> str:
    return f"{value * 100:.2f}%"


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def to_markdown(table: pd.DataFrame) -> str:
    headers = [str(column) for column in table.columns]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in table.itertuples(index=False):
        lines.append("| " + " | ".join(str(value) for value in row) + " |")
    return "\n".join(lines)


def confusion_counts(df: pd.DataFrame) -> pd.DataFrame:
    labels = ["benign", "malicious"]
    return pd.crosstab(df["label"], df["prediction"]).reindex(index=labels, columns=labels, fill_value=0)


def plot_confusion_matrix(df: pd.DataFrame, output_path: Path, title: str) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    matrix = confusion_counts(df)
    plt.figure(figsize=(5.5, 4.8))
    if sns is not None:
        sns.heatmap(matrix, annot=True, fmt="d", cmap="Purples", cbar=False)
    else:
        plt.imshow(matrix.values, cmap="Purples")
        for row_index, row in enumerate(matrix.values):
            for column_index, value in enumerate(row):
                plt.text(column_index, row_index, str(value), ha="center", va="center")
        plt.xticks(range(len(matrix.columns)), matrix.columns)
        plt.yticks(range(len(matrix.index)), matrix.index)
    plt.title(title)
    plt.xlabel("Predicted label")
    plt.ylabel("True label")
    plt.tight_layout()
    plt.savefig(output_path, dpi=200)
    plt.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate PIOMDF cross-platform validation artifacts.")
    parser.add_argument("--input-dir", default="models/cross_platform")
    parser.add_argument("--figures-dir", default="figures/confusion_matrices")
    parser.add_argument("--results-dir", default="results/cross_platform")
    args = parser.parse_args()

    input_dir = Path(args.input_dir)
    figures_dir = Path(args.figures_dir)
    results_dir = Path(args.results_dir)
    results_dir.mkdir(parents=True, exist_ok=True)

    rows = []
    for protocol_dir in sorted(path for path in input_dir.iterdir() if path.is_dir()):
        protocol = protocol_dir.name
        label = protocol_label(protocol)
        metrics = load_json(protocol_dir / "metrics.json")
        predictions = pd.read_csv(protocol_dir / "test_predictions.csv")
        plot_confusion_matrix(
            predictions,
            figures_dir / f"{protocol}_confusion_matrix.png",
            f"{label} Confusion Matrix",
        )
        rows.append(
            {
                "Protocol": label,
                "Accuracy": percent(metrics["accuracy"]),
                "Precision": percent(metrics["precision"]),
                "Recall": percent(metrics["recall"]),
                "F1-score": percent(metrics["f1"]),
                "TP": int(metrics["tp"]),
                "TN": int(metrics["tn"]),
                "FP": int(metrics["fp"]),
                "FN": int(metrics["fn"]),
                "Loss": f"{metrics['loss']:.4f}",
            }
        )

    table = pd.DataFrame(rows)
    order = [protocol.label for protocol in PROTOCOLS]
    table["_order"] = table["Protocol"].map({name: index for index, name in enumerate(order)})
    table = table.sort_values("_order").drop(columns="_order")
    table.to_csv(results_dir / "cross_platform_metrics.csv", index=False)

    markdown = [
        "# PIOMDF Cross-Platform Validation Results",
        "",
        "These results are reported separately from the standard held-out mixed-platform test split.",
        "",
        to_markdown(table),
        "",
        "Interpretation: strict source-platform transfer is substantially weaker than the mixed-platform model. This indicates that the binary-image representation supports strong mixed-platform detection when all platform families are represented during training, but single-source training does not fully generalize across file-format families in the current dataset.",
        "",
    ]
    (results_dir / "cross_platform_results.md").write_text("\n".join(markdown), encoding="utf-8")

    print("Generated cross-platform artifacts:")
    print(f"  {results_dir / 'cross_platform_metrics.csv'}")
    print(f"  {results_dir / 'cross_platform_results.md'}")
    for protocol in sorted(PROTOCOL_LABELS):
        print(f"  {figures_dir / f'{protocol}_confusion_matrix.png'}")


if __name__ == "__main__":
    main()
