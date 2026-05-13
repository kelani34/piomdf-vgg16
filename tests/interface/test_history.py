from piomdf.interface.history import (
    SupabaseConfig,
    get_supabase_config,
    is_history_configured,
    scan_history_payload,
)


def test_supabase_config_is_optional():
    assert get_supabase_config({}) is None
    assert not is_history_configured({})


def test_supabase_config_uses_service_role_key_first():
    config = get_supabase_config(
        {
            "SUPABASE_URL": "https://example.supabase.co/",
            "SUPABASE_ANON_KEY": "anon",
            "SUPABASE_SERVICE_ROLE_KEY": "service",
            "SUPABASE_SCAN_HISTORY_TABLE": "piomdf_scans",
        }
    )

    assert config == SupabaseConfig(
        url="https://example.supabase.co",
        key="service",
        table="piomdf_scans",
    )


def test_supabase_config_prefers_secret_key():
    config = get_supabase_config(
        {
            "SUPABASE_URL": "https://example.supabase.co/",
            "SUPABASE_ANON_KEY": "anon",
            "SUPABASE_SERVICE_ROLE_KEY": "service",
            "SUPABASE_SECRET_KEY": "secret",
        }
    )

    assert config is not None
    assert config.key == "secret"


def test_scan_history_payload_flattens_obfuscation():
    payload = scan_history_payload(
        {
            "filename": "sample.bin",
            "sha256": "abc",
            "file_size_bytes": 10,
            "classification": "Malicious",
            "confidence": 0.9,
            "model_path": "models/final/piomdf_vgg16.keras",
            "obfuscation": {
                "obfuscation_risk_level": "High",
                "overall_entropy": 7.8,
            },
        }
    )

    assert payload["filename"] == "sample.bin"
    assert payload["obfuscation_risk_level"] == "High"
    assert payload["overall_entropy"] == 7.8


def test_scan_history_payload_includes_user_id_when_available():
    payload = scan_history_payload({"filename": "sample.bin"}, user_id="github-123")

    assert payload["user_id"] == "github-123"


def test_scan_history_payload_includes_report_paths_when_available():
    payload = scan_history_payload(
        {"filename": "sample.bin"},
        reports={
            "simple": "/reports/simple.pdf",
            "robust": "/reports/robust.pdf",
        },
    )

    assert payload["simple_report_path"] == "/reports/simple.pdf"
    assert payload["robust_report_path"] == "/reports/robust.pdf"


def test_scan_history_payload_includes_preview_image_when_available():
    payload = scan_history_payload(
        {"filename": "sample.bin"},
        image={"dataUrl": "data:image/png;base64,abc", "width": 384, "height": 512},
    )

    assert payload["image_data_url"] == "data:image/png;base64,abc"
    assert payload["image_width"] == 384
    assert payload["image_height"] == 512
