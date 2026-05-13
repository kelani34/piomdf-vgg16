"""HTTP API for the PIOMDF Next.js analyst interface."""

from __future__ import annotations

import base64
import os
import tempfile
from io import BytesIO
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response

from piomdf.analysis.obfuscation import analyze_obfuscation
from piomdf.detection.predictor import DEFAULT_MODEL_PATH, load_detection_model, scan_binary
from piomdf.interface.history import (
    ScanHistoryError,
    check_history_connection,
    delete_scan_history,
    fetch_recent_scans,
    get_supabase_config,
    record_scan,
)
from piomdf.preprocessing.binary_to_image import binary_to_image, compute_sha256
from piomdf.reporting.pdf_report import generate_report
from piomdf.interface.storage import ReportStorageError, delete_report, download_report, get_report_storage_config, upload_report


app = FastAPI(title="PIOMDF Interface API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("PIOMDF_CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_MODEL: Any | None = None
_MODEL_ERROR: str | None = None


def _model() -> Any | None:
    global _MODEL, _MODEL_ERROR
    if _MODEL is not None or _MODEL_ERROR is not None:
        return _MODEL
    try:
        _MODEL = load_detection_model()
    except Exception as exc:  # TensorFlow or artifact availability should not block the UI.
        _MODEL_ERROR = str(exc)
    return _MODEL


def _fallback_scan(path: Path, filename: str) -> dict:
    return {
        "filename": filename,
        "file_size_bytes": path.stat().st_size,
        "sha256": compute_sha256(str(path)),
        "classification": "Unknown",
        "confidence": 0.0,
        "obfuscation": analyze_obfuscation(str(path)),
    }


def _preview_data_url(path: Path) -> tuple[str, dict[str, int]]:
    raw_image = binary_to_image(str(path))
    preview = raw_image.resize((384, 384))
    buffer = BytesIO()
    preview.save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}", {"width": raw_image.width, "height": raw_image.height}


def _timeline(scan_results: dict, model_available: bool, history_state: str, report_mode: str, storage_state: str) -> list[dict[str, str]]:
    obfuscation = scan_results.get("obfuscation") or {}
    return [
        {
            "title": "Sample Intake",
            "detail": f"{scan_results['filename']} staged for isolated analysis.",
            "status": "complete",
            "channel": "upload",
            "state": "ok",
        },
        {
            "title": "Byte Image",
            "detail": "Binary payload rendered into the PIOMDF grayscale representation.",
            "status": "complete",
            "channel": "preprocess",
            "state": "ok",
        },
        {
            "title": "Inference",
            "detail": (
                f"Model returned {scan_results['classification']} at {scan_results['confidence']:.2%}."
                if model_available
                else "Trained model unavailable; fallback static analysis completed."
            ),
            "status": "complete" if model_available else "degraded",
            "channel": "vgg16" if model_available else "fallback",
            "state": "ok" if model_available else "warn",
        },
        {
            "title": "Entropy Telemetry",
            "detail": f"{obfuscation.get('entropy_category', 'N/A')} entropy, {obfuscation.get('obfuscation_risk_level', 'N/A')} risk.",
            "status": "complete",
            "channel": "static",
            "state": "warn" if obfuscation.get("obfuscation_risk_level") == "High" else "ok",
        },
        {
            "title": "History Sync",
            "detail": history_state,
            "status": "resolved",
            "channel": "supabase",
            "state": "warn" if "not configured" in history_state.lower() else "ok",
        },
        {
            "title": "Report Ready",
            "detail": f"{report_mode.title()} report artifacts generated. {storage_state}",
            "status": "ready",
            "channel": "report",
            "state": "warn" if "local" in storage_state.lower() or "failed" in storage_state.lower() else "ok",
        },
    ]


@app.get("/health")
def health() -> dict[str, str | bool | None]:
    history_config = get_supabase_config()
    history_connection = check_history_connection()
    return {
        "status": "ok",
        "modelLoaded": _model() is not None,
        "modelPath": str(DEFAULT_MODEL_PATH),
        "modelError": _MODEL_ERROR,
        "historyConfigured": history_config is not None,
        "historyConnected": bool(history_connection.get("connected")),
        "historyError": history_connection.get("error"),
        "historyTable": history_config.table if history_config else None,
        "reportStorageConfigured": get_report_storage_config() is not None,
    }


def _storage_object_path(user_id: str | None, sha256: str, report_path: Path) -> str:
    owner = user_id or "anonymous"
    return f"{owner}/{sha256}/{report_path.name}"


def _store_reports(
    scan_results: dict,
    report_paths: dict[str, Path],
    user_id: str | None,
) -> tuple[dict[str, str], str]:
    stored_paths = {key: f"/reports/{path.name}" for key, path in report_paths.items()}
    if get_report_storage_config() is None:
        return stored_paths, "Stored locally."

    try:
        for key, path in report_paths.items():
            object_path = _storage_object_path(user_id, scan_results["sha256"], path)
            stored_paths[key] = upload_report(path, object_path) or stored_paths[key]
        return stored_paths, "Stored durably."
    except ReportStorageError as exc:
        return stored_paths, f"Durable storage failed; using local files. {exc}"


@app.post("/scan")
async def scan_sample(
    file: UploadFile = File(...),
    report_mode: str = "robust",
    x_piomdf_user: str | None = Header(default=None),
) -> dict:
    suffix = Path(file.filename or "sample.bin").suffix
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as handle:
        tmp_path = Path(handle.name)
        while chunk := await file.read(1024 * 1024):
            handle.write(chunk)

    try:
        model = _model()
        if model is not None:
            scan_results = scan_binary(tmp_path, model=model)
        else:
            scan_results = _fallback_scan(tmp_path, file.filename or tmp_path.name)
        scan_results["filename"] = file.filename or tmp_path.name

        image_data_url, image_dimensions = _preview_data_url(tmp_path)
        image_payload = {"dataUrl": image_data_url, **image_dimensions}

        reports_dir = Path("reports")
        simple_report = Path(generate_report(str(reports_dir), scan_results, report_mode="simple", source_path=tmp_path))
        robust_report = Path(generate_report(str(reports_dir), scan_results, report_mode="robust", source_path=tmp_path))
        report_paths, storage_state = _store_reports(
            scan_results,
            {"simple": simple_report, "robust": robust_report},
            x_piomdf_user,
        )

        history_state = "Supabase history is not configured; local analysis continued."
        history_row: dict | None = None
        try:
            history_row = record_scan(scan_results, user_id=x_piomdf_user, reports=report_paths, image=image_payload)
            if history_row is not None:
                history_state = "Scan summary and report links persisted to Supabase history."
        except ScanHistoryError as exc:
            history_state = str(exc)

        mode = report_mode if report_mode in {"simple", "robust"} else "robust"
        return {
            "scan": scan_results,
            "scanId": history_row.get("id") if history_row else None,
            "image": image_payload,
            "timeline": _timeline(scan_results, model is not None, history_state, mode, storage_state),
            "reports": report_paths,
            "model": {
                "loaded": model is not None,
                "path": str(DEFAULT_MODEL_PATH),
                "error": _MODEL_ERROR,
            },
        }
    finally:
        tmp_path.unlink(missing_ok=True)


@app.get("/history")
def recent_history(limit: int = 25, x_piomdf_user: str | None = Header(default=None)) -> dict[str, list[dict]]:
    try:
        return {"rows": fetch_recent_scans(limit=limit, user_id=x_piomdf_user)}
    except ScanHistoryError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


def _remove_report_file(report_path: str | None) -> None:
    if not report_path:
        return
    if report_path.startswith("/reports/storage/"):
        object_path = report_path.removeprefix("/reports/storage/")
        try:
            delete_report(object_path)
        except ReportStorageError:
            pass
        return
    filename = Path(report_path).name
    path = Path("reports") / filename
    if path.suffix.lower() == ".pdf":
        path.unlink(missing_ok=True)


@app.delete("/history/{scan_id}")
def delete_history(scan_id: int, x_piomdf_user: str | None = Header(default=None)) -> dict[str, int | bool]:
    try:
        deleted = delete_scan_history(scan_id=scan_id, user_id=x_piomdf_user)
    except ScanHistoryError as exc:
        raise HTTPException(status_code=404 if "not found" in str(exc).lower() else 502, detail=str(exc)) from exc

    _remove_report_file(deleted.get("simple_report_path"))
    _remove_report_file(deleted.get("robust_report_path"))
    return {"deleted": True, "id": scan_id}


@app.get("/reports/{filename}")
def download_report(filename: str) -> FileResponse:
    path = Path("reports") / filename
    if not path.exists() or path.suffix.lower() != ".pdf":
        raise HTTPException(status_code=404, detail="Report not found.")
    return FileResponse(path, media_type="application/pdf", filename=filename)


@app.get("/reports/storage/{object_path:path}")
def download_stored_report(object_path: str) -> Response:
    try:
        content, content_type = download_report(object_path)
    except ReportStorageError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    filename = Path(object_path).name
    return Response(
        content=content,
        media_type=content_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
