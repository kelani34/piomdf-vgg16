#!/usr/bin/env python3
"""Generate result plots and tables from PIOMDF model outputs."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/piomdf-matplotlib")

import matplotlib.pyplot as plt
import pandas as pd

try:
    import seaborn as sns
except ImportError:
    sns = None


def percent(value: float) -> str:
    return f"{value * 100:.2f}%"


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def plot_training_history(history: dict, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    head_epochs = list(range(1, len(history.get("accuracy", [])) + 1))
    fine_epochs = list(range(1, len(history.get("fine_tune_accuracy", [])) + 1))

    plt.figure(figsize=(8, 5))
    if head_epochs:
        plt.plot(head_epochs, history["accuracy"], marker="o", label="Head train")
        plt.plot(head_epochs, history["val_accuracy"], marker="o", label="Head validation")
    if fine_epochs:
        offset = len(head_epochs)
        plt.plot([offset + epoch for epoch in fine_epochs], history["fine_tune_accuracy"], marker="o", label="Fine-tune train")
        plt.plot([offset + epoch for epoch in fine_epochs], history["fine_tune_val_accuracy"], marker="o", label="Fine-tune validation")
    plt.title("PIOMDF VGG16 Training Accuracy")
    plt.xlabel("Epoch")
    plt.ylabel("Accuracy")
    plt.ylim(0, 1.05)
    plt.grid(alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(output_dir / "training_accuracy.png", dpi=200)
    plt.close()

    plt.figure(figsize=(8, 5))
    if head_epochs:
        plt.plot(head_epochs, history["loss"], marker="o", label="Head train")
        plt.plot(head_epochs, history["val_loss"], marker="o", label="Head validation")
    if fine_epochs:
        offset = len(head_epochs)
        plt.plot([offset + epoch for epoch in fine_epochs], history["fine_tune_loss"], marker="o", label="Fine-tune train")
        plt.plot([offset + epoch for epoch in fine_epochs], history["fine_tune_val_loss"], marker="o", label="Fine-tune validation")
    plt.title("PIOMDF VGG16 Training Loss")
    plt.xlabel("Epoch")
    plt.ylabel("Loss")
    plt.grid(alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(output_dir / "training_loss.png", dpi=200)
    plt.close()


def confusion_counts(df: pd.DataFrame) -> pd.DataFrame:
    labels = ["benign", "malicious"]
    matrix = pd.crosstab(df["label"], df["prediction"]).reindex(index=labels, columns=labels, fill_value=0)
    return matrix


def plot_confusion_matrix(df: pd.DataFrame, output_path: Path, title: str) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    matrix = confusion_counts(df)
    plt.figure(figsize=(5.5, 4.8))
    if sns is not None:
        sns.heatmap(matrix, annot=True, fmt="d", cmap="Blues", cbar=False)
    else:
        plt.imshow(matrix.values, cmap="Blues")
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


def write_metric_tables(metrics: dict, grouped_metrics: dict, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    summary_rows = [
        {"Metric": "Accuracy", "Value": percent(metrics["accuracy"])},
        {"Metric": "Precision", "Value": percent(metrics["precision"])},
        {"Metric": "Recall", "Value": percent(metrics["recall"])},
        {"Metric": "F1-score", "Value": percent(metrics["f1"])},
        {"Metric": "False Positives", "Value": int(metrics["fp"])},
        {"Metric": "False Negatives", "Value": int(metrics["fn"])},
        {"Metric": "Test Loss", "Value": f"{metrics['loss']:.4f}"},
    ]
    summary = pd.DataFrame(summary_rows)
    summary.to_csv(output_dir / "held_out_summary.csv", index=False)

    platform_rows = []
    for key, values in grouped_metrics.items():
        if not key.startswith("platform:"):
            continue
        platform_rows.append(
            {
                "Platform": key.split(":", 1)[1].title(),
                "Accuracy": percent(values["accuracy"]),
                "Precision": percent(values["precision"]),
                "Recall": percent(values["recall"]),
                "F1-score": percent(values["f1"]),
                "TP": int(values["tp"]),
                "TN": int(values["tn"]),
                "FP": int(values["fp"]),
                "FN": int(values["fn"]),
            }
        )
    platform_table = pd.DataFrame(platform_rows).sort_values("Platform")
    platform_table.to_csv(output_dir / "platform_metrics.csv", index=False)

    subtype_rows = []
    for key, values in grouped_metrics.items():
        if not key.startswith("subtype:"):
            continue
        subtype_rows.append(
            {
                "Subtype": key.split(":", 1)[1],
                "Accuracy": percent(values["accuracy"]),
                "Precision": percent(values["precision"]),
                "Recall": percent(values["recall"]),
                "F1-score": percent(values["f1"]),
                "TP": int(values["tp"]),
                "TN": int(values["tn"]),
                "FP": int(values["fp"]),
                "FN": int(values["fn"]),
            }
        )
    subtype_table = pd.DataFrame(subtype_rows).sort_values("Subtype")
    subtype_table.to_csv(output_dir / "subtype_metrics.csv", index=False)

    def to_markdown(table: pd.DataFrame) -> str:
        headers = [str(column) for column in table.columns]
        lines = [
            "| " + " | ".join(headers) + " |",
            "| " + " | ".join("---" for _ in headers) + " |",
        ]
        for row in table.itertuples(index=False):
            lines.append("| " + " | ".join(str(value) for value in row) + " |")
        return "\n".join(lines)

    markdown = [
        "# PIOMDF Phase 4 Results",
        "",
        "## Held-Out Test Summary",
        "",
        to_markdown(summary),
        "",
        "## Per-Platform Metrics",
        "",
        to_markdown(platform_table),
        "",
        "## Subtype Metrics",
        "",
        "Subtype precision/recall/F1 should be interpreted carefully because some subtype rows are one-class slices.",
        "",
        to_markdown(subtype_table),
        "",
    ]
    (output_dir / "results.md").write_text("\n".join(markdown), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate PIOMDF Phase 4 result artifacts.")
    parser.add_argument("--model-dir", default="models/final")
    parser.add_argument("--figures-dir", default="figures")
    parser.add_argument("--results-dir", default="results/metrics")
    args = parser.parse_args()

    model_dir = Path(args.model_dir)
    figures_dir = Path(args.figures_dir)
    results_dir = Path(args.results_dir)

    history = load_json(model_dir / "history.json")
    metrics = load_json(model_dir / "metrics.json")
    grouped_metrics = load_json(model_dir / "metrics_by_group.json")
    predictions = pd.read_csv(model_dir / "test_predictions.csv")

    plot_training_history(history, figures_dir / "training")
    plot_confusion_matrix(predictions, figures_dir / "confusion_matrices" / "held_out_confusion_matrix.png", "Held-Out Test Confusion Matrix")
    for platform, subset in predictions.groupby("platform"):
        plot_confusion_matrix(
            subset,
            figures_dir / "confusion_matrices" / f"{platform}_confusion_matrix.png",
            f"{platform.title()} Held-Out Confusion Matrix",
        )
    write_metric_tables(metrics, grouped_metrics, results_dir)

    print("Generated Phase 4 artifacts:")
    for path in (
        figures_dir / "training" / "training_accuracy.png",
        figures_dir / "training" / "training_loss.png",
        figures_dir / "confusion_matrices" / "held_out_confusion_matrix.png",
        results_dir / "held_out_summary.csv",
        results_dir / "platform_metrics.csv",
        results_dir / "subtype_metrics.csv",
        results_dir / "results.md",
    ):
        print(f"  {path}")


if __name__ == "__main__":
    main()
