import pytest

from piomdf.reporting.pdf_report import generate_report


def test_generate_report(tmp_path):
    out = generate_report(str(tmp_path / "report.pdf"), "hello")
    assert out.endswith("report.pdf")


def test_generate_robust_report_with_binary_image_source(tmp_path):
    sample = tmp_path / "sample.bin"
    sample.write_bytes(bytes(range(256)) * 4)
    scan_results = {
        "filename": "sample.bin",
        "file_size_bytes": sample.stat().st_size,
        "sha256": "a" * 64,
        "classification": "Malicious",
        "confidence": 0.91,
        "model_path": "models/final/piomdf_vgg16.keras",
        "obfuscation": {
            "overall_entropy": 7.8,
            "entropy_category": "High",
            "high_entropy_blocks": 8,
            "total_blocks": 10,
            "obfuscation_risk_level": "High",
        },
    }

    out = generate_report(str(tmp_path), scan_results, report_mode="robust", source_path=sample)

    assert out.endswith(".pdf")
    assert "robust" in out


def test_generate_report_rejects_unknown_mode(tmp_path):
    with pytest.raises(ValueError):
        generate_report(str(tmp_path), {}, report_mode="full")
