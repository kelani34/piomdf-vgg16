"""Durable report storage for the PIOMDF analyst interface."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from piomdf.interface.history import get_supabase_config, load_project_env


DEFAULT_BUCKET = "scan-reports"

load_project_env()


class ReportStorageError(RuntimeError):
    """Raised when durable report storage is configured but an operation fails."""


@dataclass(frozen=True)
class ReportStorageConfig:
    url: str
    key: str
    bucket: str = DEFAULT_BUCKET


def get_report_storage_config() -> ReportStorageConfig | None:
    supabase_config = get_supabase_config()
    if supabase_config is None:
        return None
    bucket = os.getenv("SUPABASE_REPORT_BUCKET", DEFAULT_BUCKET)
    if not bucket:
        return None
    return ReportStorageConfig(url=supabase_config.url, key=supabase_config.key, bucket=bucket)


def _headers(config: ReportStorageConfig, content_type: str | None = None) -> dict[str, str]:
    headers = {
        "apikey": config.key,
        "Authorization": f"Bearer {config.key}",
    }
    if content_type:
        headers["Content-Type"] = content_type
    return headers


def _object_url(config: ReportStorageConfig, object_path: str) -> str:
    return f"{config.url}/storage/v1/object/{config.bucket}/{object_path.lstrip('/')}"


def upload_report(
    path: Path,
    object_path: str,
    config: ReportStorageConfig | None = None,
    timeout: float = 20.0,
) -> str | None:
    """Upload a report PDF and return an application download path."""
    selected_config = config or get_report_storage_config()
    if selected_config is None:
        return None

    import requests

    response = requests.post(
        _object_url(selected_config, object_path),
        headers={**_headers(selected_config, "application/pdf"), "x-upsert": "true"},
        data=path.read_bytes(),
        timeout=timeout,
    )
    if response.status_code >= 400:
        raise ReportStorageError(f"Failed to store report: HTTP {response.status_code} {response.text}")
    return f"/reports/storage/{object_path.lstrip('/')}"


def download_report(
    object_path: str,
    config: ReportStorageConfig | None = None,
    timeout: float = 20.0,
) -> tuple[bytes, str]:
    selected_config = config or get_report_storage_config()
    if selected_config is None:
        raise ReportStorageError("Report storage is not configured.")

    import requests

    response = requests.get(_object_url(selected_config, object_path), headers=_headers(selected_config), timeout=timeout)
    if response.status_code >= 400:
        raise ReportStorageError(f"Failed to download report: HTTP {response.status_code} {response.text}")
    return response.content, response.headers.get("content-type", "application/pdf")


def delete_report(object_path: str, config: ReportStorageConfig | None = None, timeout: float = 20.0) -> bool:
    selected_config = config or get_report_storage_config()
    if selected_config is None:
        return False

    import requests

    response = requests.delete(_object_url(selected_config, object_path), headers=_headers(selected_config), timeout=timeout)
    if response.status_code >= 400 and response.status_code != 404:
        raise ReportStorageError(f"Failed to delete report: HTTP {response.status_code} {response.text}")
    return True
