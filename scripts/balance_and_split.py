#!/usr/bin/env python3
"""Create balanced train/test manifests from the raw PIOMDF sample tree."""

from __future__ import annotations

import argparse
import csv
import random
from dataclasses import dataclass
from pathlib import Path


PLATFORM_DIRS = {
    "android": {
        "benign": ("benign",),
        "malicious": ("malicious_unpacked",),
    },
    "linux": {
        "benign": ("benign",),
        "malicious": ("malicious_unpacked", "malicious_obfuscated"),
    },
    "windows": {
        "benign": ("benign",),
        "malicious": ("malicious_unpacked", "malicious_obfuscated"),
    },
}


@dataclass(frozen=True)
class Sample:
    path: Path
    platform: str
    label: str
    subtype: str


def collect_samples(raw_root: Path, platform: str, label: str) -> list[Sample]:
    samples: list[Sample] = []
    for subtype in PLATFORM_DIRS[platform][label]:
        sample_dir = raw_root / platform / subtype
        if not sample_dir.exists():
            continue
        for path in sorted(item for item in sample_dir.iterdir() if item.is_file()):
            samples.append(Sample(path=path, platform=platform, label=label, subtype=subtype))
    return samples


def balanced_split(
    benign: list[Sample],
    malicious: list[Sample],
    train_ratio: float,
    rng: random.Random,
) -> list[tuple[str, Sample]]:
    target = min(len(benign), len(malicious))
    selected: list[Sample] = []
    for class_samples in (benign, malicious):
        shuffled = class_samples[:]
        rng.shuffle(shuffled)
        selected.extend(shuffled[:target])

    rows: list[tuple[str, Sample]] = []
    by_label = {"benign": [], "malicious": []}
    for sample in selected:
        by_label[sample.label].append(sample)

    for label_samples in by_label.values():
        rng.shuffle(label_samples)
        train_count = int(len(label_samples) * train_ratio)
        rows.extend(("train", sample) for sample in label_samples[:train_count])
        rows.extend(("test", sample) for sample in label_samples[train_count:])

    return rows


def write_manifest(rows: list[tuple[str, Sample]], output_path: Path, raw_root: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=("split", "platform", "label", "subtype", "path"),
        )
        writer.writeheader()
        for split, sample in sorted(rows, key=lambda item: (item[0], item[1].platform, item[1].label, item[1].path.name)):
            writer.writerow(
                {
                    "split": split,
                    "platform": sample.platform,
                    "label": sample.label,
                    "subtype": sample.subtype,
                    "path": sample.path.relative_to(raw_root),
                }
            )


def main() -> None:
    parser = argparse.ArgumentParser(description="Balance PIOMDF raw samples and create a train/test manifest.")
    parser.add_argument("--raw-root", default="data/samples/raw")
    parser.add_argument("--output", default="data/manifests/train_test_manifest.csv")
    parser.add_argument("--train-ratio", type=float, default=0.8)
    parser.add_argument("--seed", type=int, default=1337)
    args = parser.parse_args()

    if not 0 < args.train_ratio < 1:
        raise SystemExit("--train-ratio must be between 0 and 1.")

    raw_root = Path(args.raw_root)
    if not raw_root.exists():
        raise SystemExit(f"Raw sample root not found: {raw_root}")

    rng = random.Random(args.seed)
    all_rows: list[tuple[str, Sample]] = []
    print("Balanced manifest plan:")
    for platform in PLATFORM_DIRS:
        benign = collect_samples(raw_root, platform, "benign")
        malicious = collect_samples(raw_root, platform, "malicious")
        target = min(len(benign), len(malicious))
        print(
            f"  {platform}: benign={len(benign)}, malicious={len(malicious)}, "
            f"using={target} per class"
        )
        all_rows.extend(balanced_split(benign, malicious, args.train_ratio, rng))

    output_path = Path(args.output)
    write_manifest(all_rows, output_path, raw_root)
    train_rows = sum(1 for split, _ in all_rows if split == "train")
    test_rows = sum(1 for split, _ in all_rows if split == "test")
    print(f"Wrote {output_path}: train={train_rows}, test={test_rows}, total={len(all_rows)}")


if __name__ == "__main__":
    main()
