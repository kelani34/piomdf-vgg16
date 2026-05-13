from piomdf.interface.storage import ReportStorageConfig, get_report_storage_config


def test_report_storage_config_is_optional(monkeypatch):
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)
    monkeypatch.delenv("SUPABASE_ANON_KEY", raising=False)

    assert get_report_storage_config() is None


def test_report_storage_config_uses_supabase_credentials(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.delenv("SUPABASE_SECRET_KEY", raising=False)
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "service")
    monkeypatch.setenv("SUPABASE_REPORT_BUCKET", "reports")

    assert get_report_storage_config() == ReportStorageConfig(
        url="https://example.supabase.co",
        key="service",
        bucket="reports",
    )
