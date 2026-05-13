"""Scan history persistence for the PIOMDF analyst interface."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping


DEFAULT_TABLE = "scan_history"


def load_project_env() -> None:
    """Load simple KEY=VALUE entries from the project .env when present."""
    env_path = Path(__file__).resolve().parents[2] / ".env"
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


load_project_env()


class ScanHistoryError(RuntimeError):
    """Raised when configured scan-history persistence fails."""


@dataclass(frozen=True)
class SupabaseConfig:
    url: str
    key: str
    table: str = DEFAULT_TABLE


def get_supabase_config(environ: Mapping[str, str] | None = None) -> SupabaseConfig | None:
    """Read optional Supabase scan-history configuration from environment."""
    env = os.environ if environ is None else environ
    url = env.get("SUPABASE_URL", "").rstrip("/")
    key = env.get("SUPABASE_SECRET_KEY") or env.get("SUPABASE_SERVICE_ROLE_KEY") or env.get("SUPABASE_ANON_KEY", "")
    table = env.get("SUPABASE_SCAN_HISTORY_TABLE", DEFAULT_TABLE)
    if not url or not key:
        return None
    return SupabaseConfig(url=url, key=key, table=table)


def is_history_configured(environ: Mapping[str, str] | None = None) -> bool:
    return get_supabase_config(environ) is not None


def _headers(config: SupabaseConfig, prefer: str | None = None) -> dict[str, str]:
    headers = {
        "apikey": config.key,
        "Authorization": f"Bearer {config.key}",
        "Content-Type": "application/json",
    }
    if prefer:
        headers["Prefer"] = prefer
    return headers


def _table_url(config: SupabaseConfig) -> str:
    return f"{config.url}/rest/v1/{config.table}"


def scan_history_payload(
    scan_results: dict,
    user_id: str | None = None,
    reports: dict[str, str] | None = None,
    image: dict[str, Any] | None = None,
) -> dict:
    """Project full scan output into the scan-history database shape."""
    obfuscation = scan_results.get("obfuscation") or {}
    payload = {
        "filename": scan_results.get("filename"),
        "sha256": scan_results.get("sha256"),
        "file_size_bytes": scan_results.get("file_size_bytes"),
        "classification": scan_results.get("classification"),
        "confidence": scan_results.get("confidence"),
        "obfuscation_risk_level": obfuscation.get("obfuscation_risk_level"),
        "overall_entropy": obfuscation.get("overall_entropy"),
        "model_path": scan_results.get("model_path"),
    }
    if user_id:
        payload["user_id"] = user_id
    if reports:
        payload["simple_report_path"] = reports.get("simple")
        payload["robust_report_path"] = reports.get("robust")
    if image:
        payload["image_data_url"] = image.get("dataUrl")
        payload["image_width"] = image.get("width")
        payload["image_height"] = image.get("height")
    return payload


def record_scan(
    scan_results: dict,
    user_id: str | None = None,
    reports: dict[str, str] | None = None,
    image: dict[str, Any] | None = None,
    config: SupabaseConfig | None = None,
    timeout: float = 10.0,
) -> dict | None:
    """
    Persist one scan result.

    Returns None when Supabase is not configured so callers can keep local scans
    working without special-case exception handling.
    """
    selected_config = config or get_supabase_config()
    if selected_config is None:
        return None

    import requests

    response = requests.post(
        _table_url(selected_config),
        headers=_headers(selected_config, prefer="return=representation"),
        json=scan_history_payload(scan_results, user_id=user_id, reports=reports, image=image),
        params={"select": "id"},
        timeout=timeout,
    )
    if response.status_code >= 400:
        raise ScanHistoryError(f"Failed to record scan history: HTTP {response.status_code} {response.text}")
    rows = response.json()
    return rows[0] if rows else {}


def fetch_recent_scans(
    limit: int = 25,
    user_id: str | None = None,
    config: SupabaseConfig | None = None,
    timeout: float = 10.0,
) -> list[dict]:
    """Fetch recent scan-history rows from Supabase."""
    selected_config = config or get_supabase_config()
    if selected_config is None:
        return []

    import requests

    safe_limit = max(1, min(limit, 100))
    params = {
        "select": (
            "created_at,user_id,filename,classification,confidence,file_size_bytes,"
            "sha256,obfuscation_risk_level,overall_entropy,model_path,"
            "simple_report_path,robust_report_path,image_data_url,image_width,image_height,id"
        ),
        "order": "created_at.desc",
        "limit": str(safe_limit),
    }
    if user_id:
        params["user_id"] = f"eq.{user_id}"
    response = requests.get(
        _table_url(selected_config),
        headers=_headers(selected_config),
        params=params,
        timeout=timeout,
    )
    if response.status_code >= 400:
        raise ScanHistoryError(f"Failed to fetch scan history: HTTP {response.status_code} {response.text}")
    return list(response.json())


def delete_scan_history(
    scan_id: int,
    user_id: str | None = None,
    config: SupabaseConfig | None = None,
    timeout: float = 10.0,
) -> dict:
    """Delete one scan-history row and return the deleted row."""
    selected_config = config or get_supabase_config()
    if selected_config is None:
        raise ScanHistoryError("History storage is not configured.")

    import requests

    params = {
        "id": f"eq.{scan_id}",
        "select": "id,simple_report_path,robust_report_path",
    }
    if user_id:
        params["user_id"] = f"eq.{user_id}"

    response = requests.delete(
        _table_url(selected_config),
        headers=_headers(selected_config, prefer="return=representation"),
        params=params,
        timeout=timeout,
    )
    if response.status_code >= 400:
        raise ScanHistoryError(f"Failed to delete scan history: HTTP {response.status_code} {response.text}")
    rows = response.json()
    if not rows:
        raise ScanHistoryError("Scan history row was not found.")
    return dict(rows[0])


def check_history_connection(
    config: SupabaseConfig | None = None,
    timeout: float = 10.0,
) -> dict[str, str | bool | None]:
    """Check whether the configured history table is reachable."""
    selected_config = config or get_supabase_config()
    if selected_config is None:
        return {"configured": False, "connected": False, "table": None, "error": "History storage is not configured."}

    import requests

    try:
        response = requests.get(
            _table_url(selected_config),
            headers=_headers(selected_config),
            params={"select": "id", "limit": "1"},
            timeout=timeout,
        )
    except requests.RequestException as exc:
        return {
            "configured": True,
            "connected": False,
            "table": selected_config.table,
            "error": str(exc),
        }
    if response.status_code >= 400:
        return {
            "configured": True,
            "connected": False,
            "table": selected_config.table,
            "error": f"HTTP {response.status_code} {response.text}",
        }
    return {"configured": True, "connected": True, "table": selected_config.table, "error": None}
