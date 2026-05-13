# PIOMDF - Platform Independent Obfuscated Malware Detection Framework

## Overview

PIOMDF is an AI-driven malware detection framework designed to analyze Windows PE, Linux ELF, Android APK, and raw binary files through a shared platform-independent preprocessing pipeline. Instead of extracting operating-system-specific features such as PE headers, ELF sections, APK manifests, permissions, imports, or API calls, PIOMDF reads each file as raw bytes and converts the byte stream into a grayscale image. A VGG16 convolutional neural network adapted through transfer learning then classifies the image as benign or malicious.

The framework also includes entropy-based obfuscation analysis, automated PDF report generation, analyst interfaces, persistent scan history, report storage, real-time directory monitoring, and quarantine workflow. It was developed as a final-year cybersecurity research project to explore the intersection of platform-independent preprocessing, obfuscated malware detection, deep learning, and analyst-ready prototype deployment.

## Supported Claim

The measured result supports this claim:

> PIOMDF demonstrates strong mixed-platform malware detection when Windows PE, Linux ELF, and Android APK samples are represented during training. It achieved 96.41% F1-score on the balanced held-out mixed-platform test split.

The project should not be described as a fully unrestricted zero-shot detector for completely unseen platform families. Strict source-platform transfer was weak in the current experiments, especially PE -> ELF. The correct framing is:

- The preprocessing pipeline is platform-independent because it operates on raw bytes.
- The trained classifier performs strongly when target platform families are represented in training.
- Strict single-source cross-platform generalization remains a limitation and future-work direction.

## Key Features

- **Platform-independent preprocessing:** Converts arbitrary binary files into grayscale images without parsing platform-specific metadata.
- **VGG16 transfer learning:** Uses a VGG16 CNN with a custom binary classification head for malware detection.
- **Obfuscation evidence:** Computes Shannon entropy and high-entropy block metrics to identify packed, compressed, encrypted, or suspiciously random regions.
- **Simple and robust PDF reports:** Generates analyst-readable reports with verdicts, telemetry, recommendations, and binary image evidence.
- **Streamlit analyst interface:** Provides local manual scanning and report generation.
- **FastAPI backend:** Exposes scan, report, health, and history endpoints for web integration.
- **Next.js analyst dashboard:** Provides authenticated scan, reports, history, and settings pages.
- **Supabase integration:** Optionally persists scan history and durable report storage.
- **Directory monitoring and quarantine:** Uses Watchdog to scan newly created files and quarantine malicious detections.
- **Reproducible artifacts:** Includes runbooks, metrics, figures, model outputs, tests, and thesis drafts.

## Project Structure

```text
PIOMDF/
├── app.py                              # Streamlit entrypoint wrapper
├── piomdf/
│   ├── preprocessing/                  # Binary-to-image conversion and dataset helpers
│   ├── detection/                      # VGG16 model, trainer, predictor
│   ├── analysis/                       # Entropy and obfuscation analysis
│   ├── evaluation/                     # Metrics and cross-platform protocol helpers
│   ├── reporting/                      # PDF report generation
│   ├── interface/                      # Streamlit app, FastAPI API, monitor, history, storage
│   └── db/                             # SQLAlchemy schema and Alembic migrations
├── interface/web/                      # Next.js analyst interface
├── scripts/                            # Dataset acquisition, ingestion, balancing, artifact generation
├── models/final/                       # Final trained model artifacts
├── results/metrics/                    # Held-out evaluation tables and interpretation notes
├── results/cross_platform/             # Strict cross-platform validation results
├── figures/training/                   # Training accuracy/loss plots
├── figures/confusion_matrices/         # Confusion matrices
├── reports/                            # Generated sample PDF reports
└── tests/                              # Unit and integration tests
```

## System Architecture

PIOMDF is built as a modular pipeline:

```text
Manual upload / watched directory
        |
File metadata and SHA-256
        |
Binary-to-image preprocessing
        |
VGG16 inference + entropy analysis
        |
Verdict, confidence, entropy risk, recommendations
        |
PDF report + dashboard + history + quarantine
```

The five core components are:

1. **Binary-to-image preprocessing:** Reads raw bytes and converts them into 224x224 grayscale-derived image tensors.
2. **VGG16 transfer-learning detection engine:** Classifies binary images as benign or malicious.
3. **Obfuscation analysis layer:** Computes entropy and high-entropy block evidence.
4. **Automated reporting engine:** Generates simple and robust PDF reports.
5. **Analyst interface and monitoring:** Provides local and web UIs, scan history, report retrieval, monitoring, and quarantine.

## Dataset Summary

The current capped experimental pass uses Windows PE, Linux ELF, and Android APK samples.

### Raw Sample Inventory

| Platform | Benign | Malicious Unpacked | Malicious Obfuscated |
| --- | ---: | ---: | ---: |
| Android APK | 1,000 | 972 | 2 local files ignored by manifest |
| Linux ELF | 1,000 | 639 | 500 |
| Windows PE | 1,000 | 866 | 352 |

### Balanced Manifest

The final balanced 80/20 train/test manifest is stored at:

```text
data/manifests/train_test_manifest.csv
```

| Platform | Train Benign | Train Malicious | Test Benign | Test Malicious | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| Android APK | 777 | 777 | 195 | 195 | 1,944 |
| Linux ELF | 800 | 800 | 200 | 200 | 2,000 |
| Windows PE | 800 | 800 | 200 | 200 | 2,000 |
| **Total** | **2,377** | **2,377** | **595** | **595** | **5,944** |

The image corpus contains:

```text
data/images/raw: 6,331 PNG files
```
content: 
```csv
test,android,benign,benign,android/benign/e3008b6e4224a6c76ed253ab03e2d6c1b08af733effe21fbb91b9f3406eac499.apk
```

The image corpus is larger than the balanced manifest because it preserves all converted samples, while the manifest defines the controlled balanced subset used for training and final evaluation.

## Dataset Sources

The project documentation and scripts reference the following sample sources:

- **MalwareBazaar / abuse.ch:** Malicious Windows PE, Linux ELF, and Android APK samples.
- **F-Droid:** Benign Android APK samples.
- **CICMalDroid 2020:** Android dataset reference/alternative source.
- **Clean Linux host directories:** Benign Linux ELF samples from standard system paths such as `/bin`, `/usr/bin`, and `/sbin`.
- **Clean Windows installation and portable open-source applications:** Benign Windows PE samples.
- **UPX:** Generated packed/obfuscated Windows PE and Linux ELF subsets.
- **VX-Underground / VirusShare archives:** Staged Android malicious archive source where available.

Raw malware samples are intentionally not committed to this repository.

## Results

### Overall Held-Out Test Results

| Metric | Value |
| --- | ---: |
| Accuracy | 96.39% |
| Precision | 95.70% |
| Recall | 97.14% |
| F1-score | 96.41% |
| False Positives | 26 |
| False Negatives | 17 |
| Test Loss | 0.1087 |

### Per-Platform Results

| Platform | Accuracy | Precision | Recall | F1-score |
| --- | ---: | ---: | ---: | ---: |
| Android APK | 92.82% | 92.82% | 92.82% | 92.82% |
| Linux ELF | 99.50% | 99.01% | 100.00% | 99.50% |
| Windows PE | 96.75% | 95.17% | 98.50% | 96.81% |

### Obfuscation Result

The available held-out malicious obfuscated subset achieved 100.00% accuracy in the current experimental distribution. This should be interpreted carefully: the result is strong for the collected samples, but it does not prove coverage of every obfuscation technique, packer, encrypted loader, or metamorphic transformation.

### Strict Cross-Platform Validation

These experiments are reported separately from the standard mixed-platform held-out split.

| Protocol | Accuracy | Precision | Recall | F1-score |
| --- | ---: | ---: | ---: | ---: |
| PE -> ELF | 46.75% | 45.39% | 32.00% | 37.54% |
| PE -> APK | 55.64% | 53.09% | 96.92% | 68.60% |
| PE + ELF -> APK | 51.79% | 50.92% | 99.49% | 67.36% |

Interpretation: strict single-source platform transfer is weak in the current experiments. PIOMDF should be claimed as strong mixed-platform detection with platform-independent preprocessing, not as a solved zero-shot platform-generalization system.

## Figures and Artifacts

Generated result artifacts are stored here:

```text
figures/training/training_accuracy.png
figures/training/training_loss.png
figures/confusion_matrices/held_out_confusion_matrix.png
figures/confusion_matrices/android_confusion_matrix.png
figures/confusion_matrices/linux_confusion_matrix.png
figures/confusion_matrices/windows_confusion_matrix.png
figures/confusion_matrices/pe_to_elf_confusion_matrix.png
figures/confusion_matrices/pe_to_apk_confusion_matrix.png
figures/confusion_matrices/pe_elf_to_apk_confusion_matrix.png
results/metrics/results.md
results/metrics/interpretation.md
results/cross_platform/cross_platform_results.md
```

## Model Artifacts

The final trained model artifacts are stored under:

```text
models/final/
```

Expected artifacts:

```text
models/final/piomdf_vgg16.keras
models/final/piomdf_vgg16.weights.h5
models/final/history.json
models/final/metrics.json
models/final/metrics_by_group.json
models/final/test_predictions.csv
```

Training was performed in Google Colab using a GPU-enabled runtime. The trained artifacts were exported back into the repository for evaluation, reporting, and prototype integration.

## Hosting and Downloading Model Artifacts

The `models/final/` directory is large, about 314 MB in the current workspace. It should not be committed directly into normal Git history. Host the trained model artifacts on Hugging Face Hub and let users download them after cloning the repository.

Recommended hosting option:

- **Hugging Face Hub model repository.** The PIOMDF final model artifacts are hosted at `https://huggingface.co/k3hl/piomdf-vgg16/tree/main/final`. Hugging Face is a better fit than normal Git for ML artifacts because it is designed for model files, versioned model repositories, model cards, and direct artifact download links.

Current Hugging Face repo layout:

```text
final/piomdf_vgg16.keras
final/history.json
final/metrics.json
final/metrics_by_group.json
final/test_predictions.csv
```

Only `final/piomdf_vgg16.keras` is required for users who only want to run inference. The `.weights.h5` file is optional because the `.keras` file already contains the full saved model. Uploading only the `.keras` file plus the small JSON/CSV evidence files is faster than uploading both large model formats.

The Hugging Face model card should state:

- The model is for academic malware-detection research.
- It was trained on a capped mixed-platform PE/ELF/APK experimental dataset.
- It achieved 96.41% F1-score on the balanced mixed-platform held-out split.
- Strict single-source cross-platform generalization remains limited.
- Raw malware samples are not included.

After cloning the repo, users can download the model artifacts with:

```bash
python scripts/download_models.py
```

This downloads from `k3hl/piomdf-vgg16` by default and writes the artifacts into local `models/final/`.

The explicit equivalent command is:

```bash
python scripts/download_models.py \
  --hf-repo "k3hl/piomdf-vgg16" \
  --remote-prefix "final"
```

If the Hugging Face repo is made private later, create a read token and pass it through `HF_TOKEN`:

```bash
export HF_TOKEN="hf_your_read_token"
python scripts/download_models.py
```

You can also override the default repo through environment variables:

```bash
export PIOMDF_HF_REPO="k3hl/piomdf-vgg16"
export PIOMDF_HF_REMOTE_PREFIX="final"
export PIOMDF_HF_REVISION="main"
python scripts/download_models.py
```

The downloader writes files into `models/final/` and verifies that all required artifacts exist.

## Installation

### Python Backend

Use Python 3.9 or newer.

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

Run the test suite:

```bash
pytest -q
```

Current verified result:

```text
33 passed
```


## Running the FastAPI Backend

```bash
python -m uvicorn piomdf.interface.api:app --reload --port 8000
```

Useful endpoints include:

```text
GET  /health
POST /scan
GET  /history
GET  /reports/{filename}
```

## Running the Next.js Analyst Interface

The TypeScript/Tailwind interface lives under `interface/web` and communicates with the FastAPI backend.

```bash
python -m uvicorn piomdf.interface.api:app --reload --port 8000
cd interface/web
bun install
bun run dev
```

Open:

```text
http://localhost:3000
```

Set `PIOMDF_API_URL` or `NEXT_PUBLIC_PIOMDF_API_URL` if the backend runs somewhere other than `http://127.0.0.1:8000`.

The web interface includes:

- Authenticated dashboard.
- Manual file scan.
- Byte-image preview.
- Simple and robust report downloads.
- Scan history.
- History restore.
- Delete/cleanup behavior.
- Settings and health status.

## Optional Supabase Configuration

Scan history and durable report storage can be enabled with Supabase.

Backend environment:

```bash
export SUPABASE_URL="https://YOUR_PROJECT.supabase.co"
export SUPABASE_SECRET_KEY="YOUR_SUPABASE_SECRET_KEY"
export SUPABASE_SCAN_HISTORY_TABLE="scan_history"
export SUPABASE_REPORT_BUCKET="scan-reports"
export DATABASE_URL="postgresql+psycopg://..."
```

Web environment:

```bash
AUTH_SECRET="generate-with-openssl-rand-base64-32"
AUTH_URL="http://localhost:3000"
AUTH_TRUST_HOST="true"
AUTH_GITHUB_ID="YOUR_GITHUB_OAUTH_CLIENT_ID"
AUTH_GITHUB_SECRET="YOUR_GITHUB_OAUTH_CLIENT_SECRET"
PIOMDF_API_URL="http://127.0.0.1:8000"
NEXT_PUBLIC_PIOMDF_API_URL="/api/piomdf"
```

Apply database migrations:

```bash
alembic upgrade head
```


## Training

The standard training command is:

```bash
python -m piomdf.detection.trainer \
  --manifest data/manifests/train_test_manifest.csv \
  --images-root data/images/raw \
  --output-dir models/final \
  --epochs 10 \
  --fine-tune-epochs 5 \
  --batch-size 32
```

Dry-run validation:

```bash
python -m piomdf.detection.trainer \
  --manifest data/manifests/train_test_manifest.csv \
  --images-root data/images/raw \
  --dry-run
```

The validated dry-run counts for the final standard split were:

```text
train_samples=4280
validation_samples=474
test_samples=1190
```

The final thesis run used Google Colab GPU acceleration.

## Cross-Platform Validation

Protocols:

```text
PE -> ELF
PE -> APK
PE + ELF -> APK
```

These experiments test strict transfer to a platform family absent from training and should be discussed separately from the standard held-out mixed-platform evaluation.

## Generating Result Artifacts

Generate standard Phase 4 tables and figures:

```bash
python scripts/generate_artifacts.py
```

Generate cross-platform tables and confusion matrices:

```bash
python scripts/generate_cross_platform_artifacts.py
```

## Reports

The report exporter supports two modes:

- **Simple:** concise scan summary.
- **Robust:** analyst summary, composite risk score, detection telemetry, recommendations, and grayscale binary image evidence.

Reports are written to:

```text
reports/
```

When Supabase Storage is configured, reports can also be uploaded to a private storage bucket and retrieved through persisted history links.

## Malware Safety and Sandbox Constraints

This project handles suspicious and malicious binaries. Follow malware-safe procedures.

Minimum safety rules:

1. Do not execute malicious samples.
2. Do not make malicious samples executable with `chmod +x`.
3. Do not expose malware samples through public repositories or public storage.
4. Use isolated VMs or containers for acquisition and preprocessing.
5. Disable network access before raw malware preprocessing or obfuscation generation.
6. Keep credentials and service keys out of Git.

Before raw binary preprocessing:

```bash
sudo ip link set eth0 down
# preprocess samples
sudo ip link set eth0 up
```

For isolated Docker execution:

```bash
docker run -it --rm \
  --network none \
  -v ~/PIOMDF/data/samples:/piomdf/data/samples \
  -v ~/PIOMDF/data/images:/piomdf/data/images \
  -v ~/PIOMDF/piomdf:/piomdf/piomdf \
  -v ~/PIOMDF/results:/piomdf/results \
  -v ~/PIOMDF/figures:/piomdf/figures \
  piomdf:v1
```

The `--network none` flag is important because it prevents a sample inside the container from reaching the internet, local network, or host network.

## Testing

Run all tests:

```bash
pytest -q
```

The test suite covers:

- Binary-to-image conversion.
- Image augmentation.
- Dataset builder helpers.
- Entropy and obfuscation analysis.
- VGG16 model metadata.
- Predictor and scan pipeline behavior.
- Trainer dry-run, platform filtering, grouped metrics.
- Evaluation metrics and cross-platform protocol helpers.
- PDF report generation.
- Streamlit app metadata.
- Monitor and quarantine workflow.
- Supabase history payloads.
- Report storage configuration.

## Limitations

- The dataset is a capped academic experimental corpus, not a full production-scale malware feed.
- Strict single-source cross-platform transfer remains weak.
- Android APK performance is lower than Windows PE and Linux ELF performance.
- Runtime behavior, sandbox execution, memory forensics, and system-call telemetry are not included.
- Monitoring is directory-level, not a full endpoint detection and response product.
- Obfuscation coverage is limited to the collected/generated subsets and does not cover every packer or metamorphic technique.
- Full trained-model inference requires a TensorFlow-capable environment.

## Future Work

- Domain adaptation and contrastive learning for stronger cross-platform transfer.
- Larger and more diverse malware-family datasets.
- Additional packers, encrypted loaders, commercial APK protectors, and adversarial samples.
- Comparison with EfficientNet, ResNet, ConvNeXt, Vision Transformers, and lightweight mobile architectures.
- Explainability with Grad-CAM, saliency maps, or entropy overlays.
- Hybrid static and dynamic analysis.
- Production hardening with SIEM export, audit logs, role-based access control, batch scanning, and secure sample vault integration.
- Expansion to macOS Mach-O, iOS IPA, firmware, and IoT binaries.

It includes academic literature, dataset/sample sources, and implementation/tool references used in the report.

## License and Access Notes

This repository is an academic final-year project. Raw malware samples, secrets, service-role keys, and private deployment configuration should not be committed or shared publicly. If the repository or live prototype is private, access should be provided only to the supervisor or examiner on request.
