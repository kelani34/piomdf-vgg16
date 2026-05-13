# PIOMDF Cross-Platform Validation Results

These results are reported separately from the standard held-out mixed-platform test split.

| Protocol | Accuracy | Precision | Recall | F1-score | TP | TN | FP | FN | Loss |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PE -> ELF | 46.75% | 45.39% | 32.00% | 37.54% | 64 | 123 | 77 | 136 | 2.3045 |
| PE -> APK | 55.64% | 53.09% | 96.92% | 68.60% | 189 | 28 | 167 | 6 | 1.5554 |
| PE + ELF -> APK | 51.79% | 50.92% | 99.49% | 67.36% | 194 | 8 | 187 | 1 | 2.6459 |

Interpretation: strict source-platform transfer is substantially weaker than the mixed-platform model. This indicates that the binary-image representation supports strong mixed-platform detection when all platform families are represented during training, but single-source training does not fully generalize across file-format families in the current dataset.
