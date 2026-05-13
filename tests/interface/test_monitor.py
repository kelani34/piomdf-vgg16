from piomdf.interface.monitor import QuarantineHandler, quarantine_file


def test_quarantine_file(tmp_path):
    src = tmp_path / "sample.bin"
    src.write_bytes(b"abc")
    qdir = tmp_path / "quarantine"
    out = quarantine_file(str(src), str(qdir))
    assert out.endswith("sample.bin")


def test_created_malicious_file_is_quarantined(tmp_path):
    src = tmp_path / "sample.bin"
    src.write_bytes(b"abc")
    qdir = tmp_path / "quarantine"
    reports = tmp_path / "reports"

    handler = QuarantineHandler(
        quarantine_dir=str(qdir),
        reports_dir=str(reports),
        scan_callback=lambda path: {"classification": "Malicious"},
    )
    event = type("Event", (), {"is_directory": False, "src_path": str(src)})()

    handler.on_created(event)

    assert not src.exists()
    assert (qdir / "sample.bin").exists()
