"""Download PIOMDF trained model artifacts from Hugging Face Hub.

Recommended Hugging Face repo layout:

    final/piomdf_vgg16.keras
    final/history.json
    final/metrics.json
    final/metrics_by_group.json
    final/test_predictions.csv

The script also supports a flat repo layout when --remote-prefix "" is used.
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


REQUIRED_FILES = (
    "piomdf_vgg16.keras",
)

OPTIONAL_FILES = (
    "piomdf_vgg16.weights.h5",
    "history.json",
    "metrics.json",
    "metrics_by_group.json",
    "test_predictions.csv",
)


def build_hf_url(repo_id: str, revision: str, remote_path: str) -> str:
    encoded_repo = "/".join(urllib.parse.quote(part, safe="") for part in repo_id.split("/"))
    encoded_revision = urllib.parse.quote(revision, safe="")
    encoded_path = "/".join(urllib.parse.quote(part, safe="") for part in remote_path.split("/"))
    return f"https://huggingface.co/{encoded_repo}/resolve/{encoded_revision}/{encoded_path}"


def download_file(url: str, destination: Path, token: str | None = None) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url)
    if token:
        request.add_header("Authorization", f"Bearer {token}")

    with urllib.request.urlopen(request) as response:
        with tempfile.NamedTemporaryFile(delete=False, dir=str(destination.parent)) as temp_file:
            shutil.copyfileobj(response, temp_file)
            temp_path = Path(temp_file.name)
    temp_path.replace(destination)


def validate_output(output_dir: Path) -> list[str]:
    return [filename for filename in REQUIRED_FILES if not (output_dir / filename).is_file()]


def main() -> int:
    parser = argparse.ArgumentParser(description="Download PIOMDF model artifacts from Hugging Face Hub.")
    parser.add_argument("--hf-repo", default=os.environ.get("PIOMDF_HF_REPO", "k3hl/piomdf-vgg16"), help="Hugging Face model repo ID, e.g. username/piomdf-vgg16.")
    parser.add_argument("--revision", default=os.environ.get("PIOMDF_HF_REVISION", "main"), help="Hugging Face revision, branch, or tag.")
    parser.add_argument("--remote-prefix", default=os.environ.get("PIOMDF_HF_REMOTE_PREFIX", "final"), help="Remote folder containing the model files. Use empty string for repo root.")
    parser.add_argument("--output-dir", default="models/final", help="Local output directory.")
    parser.add_argument("--token", default=os.environ.get("HF_TOKEN"), help="Optional Hugging Face token for private repos.")
    args = parser.parse_args()

    if not args.hf_repo:
        parser.error("Provide --hf-repo or set PIOMDF_HF_REPO.")

    output_dir = Path(args.output_dir)
    prefix = args.remote_prefix.strip("/")

    for filename in REQUIRED_FILES + OPTIONAL_FILES:
        remote_path = f"{prefix}/{filename}" if prefix else filename
        url = build_hf_url(args.hf_repo, args.revision, remote_path)
        destination = output_dir / filename
        print(f"Downloading {remote_path} -> {destination}")
        try:
            download_file(url, destination, token=args.token)
        except urllib.error.HTTPError as exc:
            if filename in OPTIONAL_FILES and exc.code == 404:
                print(f"Skipping optional missing file: {remote_path}")
                continue
            raise SystemExit(f"Failed to download {remote_path}: HTTP {exc.code}. Check repo ID, revision, path, and token.") from exc

    missing = validate_output(output_dir)
    if missing:
        raise SystemExit(f"Download finished, but required files are missing: {', '.join(missing)}")

    print(f"Model artifacts are ready in {output_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
