# PIOMDF Phase 4 Results

## Held-Out Test Summary

| Metric | Value |
| --- | --- |
| Accuracy | 96.39% |
| Precision | 95.70% |
| Recall | 97.14% |
| F1-score | 96.41% |
| False Positives | 26 |
| False Negatives | 17 |
| Test Loss | 0.1087 |

## Per-Platform Metrics

| Platform | Accuracy | Precision | Recall | F1-score | TP | TN | FP | FN |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Android | 92.82% | 92.82% | 92.82% | 92.82% | 181 | 181 | 14 | 14 |
| Linux | 99.50% | 99.01% | 100.00% | 99.50% | 200 | 198 | 2 | 0 |
| Windows | 96.75% | 95.17% | 98.50% | 96.81% | 197 | 190 | 10 | 3 |

## Subtype Metrics

Subtype precision/recall/F1 should be interpreted carefully because some subtype rows are one-class slices.

| Subtype | Accuracy | Precision | Recall | F1-score | TP | TN | FP | FN |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| benign | 95.63% | 0.00% | 0.00% | 0.00% | 0 | 569 | 26 | 0 |
| malicious_obfuscated | 100.00% | 100.00% | 100.00% | 100.00% | 160 | 0 | 0 | 0 |
| malicious_unpacked | 96.09% | 100.00% | 96.09% | 98.01% | 418 | 0 | 0 | 17 |
