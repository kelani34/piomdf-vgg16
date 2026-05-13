# Interpretation Notes

## 1. Main Held-Out Test Finding

The primary PIOMDF model achieved strong performance on the balanced mixed-platform held-out test split:

| Metric | Value |
| --- | ---: |
| Accuracy | 96.39% |
| Precision | 95.70% |
| Recall | 97.14% |
| F1-score | 96.41% |

This result supports the claim that PIOMDF can classify malware and benign files effectively when Windows PE, Linux ELF, and Android APK samples are represented during training. The result also exceeds the project target of greater than 95% F1-score on the standard mixed-platform test split.

## 2. Per-Platform Interpretation

| Platform | Accuracy | F1-score |
| --- | ---: | ---: |
| Android APK | 92.82% | 92.82% |
| Linux ELF | 99.50% | 99.50% |
| Windows PE | 96.75% | 96.81% |

Linux ELF achieved the strongest platform-level result. Windows PE also performed strongly. Android APK was the weakest of the three platforms but still achieved a usable F1-score above 92%. This suggests that Android APK visual structure is less easily separated by the current model than PE and ELF images, or that the Android subset contains greater intra-class variability.

## 3. Obfuscation Interpretation

The held-out test split detected the malicious obfuscated subset with 100% accuracy in the available sample distribution. This supports the claim that the binary-image representation can capture UPX/packed visual artifacts in the current Windows/Linux obfuscated subset.

This claim should be made carefully. The obfuscated subset result is strong for the collected data, but it should not be generalized to every possible obfuscation method. Future work should test additional packers, encrypted loaders, commercial APK packers, metamorphic malware, and adversarially modified samples.

## 4. Cross-Platform Validation Interpretation

| Protocol | Accuracy | Precision | Recall | F1-score |
| --- | ---: | ---: | ---: | ---: |
| PE -> ELF | 46.75% | 45.39% | 32.00% | 37.54% |
| PE -> APK | 55.64% | 53.09% | 96.92% | 68.60% |
| PE + ELF -> APK | 51.79% | 50.92% | 99.49% | 67.36% |

The strict cross-platform validation experiments show weak single-source transfer. A model trained only on Windows PE samples did not generalize reliably to Linux ELF or Android APK. Adding Linux ELF to the training source did not produce strong APK performance either.

This means the final thesis should not claim unrestricted zero-shot platform generalization. The stronger and more accurate claim is that PIOMDF provides platform-independent preprocessing and strong mixed-platform detection when representative platform families are included in training.

The weak strict-transfer result is still valuable. It identifies a boundary of the current framework and provides a clear future-work direction: improved domain adaptation, platform-balanced contrastive learning, larger datasets, and more diverse obfuscation coverage.

## 5. Comparison With EMBER and HMLET

EMBER is a Windows PE benchmark based on extracted PE static features. PIOMDF should not be presented as a direct replacement benchmark for EMBER because PIOMDF operates on raw byte images and covers PE, ELF, and APK samples, while EMBER is PE-specific. A fair comparison is conceptual:

| Framework | Scope | Feature Strategy | Limitation Compared With PIOMDF |
| --- | --- | --- | --- |
| EMBER | Windows PE | PE static feature extraction | Does not natively support ELF or APK, and relies on PE-specific structure. |
| HMLET | Cross-platform Windows/Linux | Wavelet-based cross-platform feature representation | Does not include Android in the reported protocol and did not focus on heavily obfuscated malware. |
| PIOMDF | Windows PE, Linux ELF, Android APK | Raw binary-to-image representation with VGG16 transfer learning | Strong mixed-platform detection, but weak strict single-source transfer in current experiments. |

The defensible comparison is therefore:

- PIOMDF expands the experimental scope beyond PE-only detection by including Windows PE, Linux ELF, and Android APK files.
- PIOMDF avoids platform-specific static feature extraction during preprocessing.
- PIOMDF achieves strong mixed-platform held-out detection with 96.41% F1-score.
- PIOMDF does not outperform cross-platform literature under strict zero-shot transfer in the current experiment; instead, its cross-platform transfer results reveal a limitation.

## 6. Recommended Thesis Claim

Use this claim:

> PIOMDF demonstrates that a shared binary-to-image preprocessing pipeline combined with VGG16 transfer learning can achieve strong malware detection across a heterogeneous mixed-platform dataset containing Windows PE, Linux ELF, and Android APK samples, reaching 96.41% F1-score on a balanced held-out test split. However, strict single-source cross-platform transfer remains limited, indicating that representative platform coverage during training is necessary for reliable performance.

Avoid this claim:

> PIOMDF can reliably detect malware from completely unseen platform families without training exposure.

## 7. Limitation/Future Work Text

Suggested limitation:

> Although PIOMDF uses a platform-independent preprocessing pipeline, the cross-platform validation experiments show that the trained classifier does not fully generalize when an entire platform family is absent from training. This distinction is important: the input representation is platform-agnostic, but the learned decision boundary still benefits from representative examples from each platform family.

Suggested future work:

> Future research should investigate domain adaptation, contrastive learning, larger platform-balanced datasets, additional packers and obfuscators, and few-shot adaptation methods to improve strict cross-platform transfer.
