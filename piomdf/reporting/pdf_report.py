"""
PIOMDF - Platform Independent Obfuscated Malware Detection Framework
Component 4: Automated Reporting Engine
"""

from __future__ import annotations

from datetime import datetime
from html import escape
from io import BytesIO
from pathlib import Path


def _write_fallback_pdf(output_path: str, scan_results: dict) -> None:
    """Write a minimal PDF when ReportLab is not available."""
    title = "PIOMDF Automated Analysis Report"
    filename = str(scan_results.get("filename", "N/A")).replace("(", "[").replace(")", "]")
    content = f"{title}\\nFilename: {filename}\\n"
    stream = f"BT /F1 12 Tf 72 720 Td ({content}) Tj ET"
    pdf = (
        "%PDF-1.4\n"
        "1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n"
        "2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n"
        "3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        "/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >> endobj\n"
        "4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n"
        f"5 0 obj << /Length {len(stream)} >> stream\n{stream}\nendstream endobj\n"
        "xref\n0 6\n0000000000 65535 f \n"
        "trailer << /Root 1 0 R /Size 6 >>\nstartxref\n0\n%%EOF\n"
    )
    Path(output_path).write_bytes(pdf.encode("latin-1", errors="replace"))


def _output_path(output_dir: str, scan_results: dict, report_mode: str) -> str:
    output_target = Path(output_dir)
    if output_target.suffix.lower() == ".pdf":
        output_target.parent.mkdir(parents=True, exist_ok=True)
        return str(output_target)

    output_target.mkdir(parents=True, exist_ok=True)
    timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    sha256 = scan_results.get("sha256", "unknown_hash")
    return str(output_target / f"{timestamp_str}_{report_mode}_{sha256}.pdf")


def _risk_score(scan_results: dict) -> int:
    classification = scan_results.get("classification", "Unknown")
    confidence = float(scan_results.get("confidence") or 0.0)
    obfuscation = scan_results.get("obfuscation") or {}
    entropy = float(obfuscation.get("overall_entropy") or 0.0)
    total_blocks = int(obfuscation.get("total_blocks") or 0)
    high_blocks = int(obfuscation.get("high_entropy_blocks") or 0)
    density = high_blocks / total_blocks if total_blocks else 0.0

    score = int(confidence * 55)
    if classification == "Malicious":
        score += 25
    elif classification == "Unknown":
        score += 10
    if entropy >= 7.5:
        score += 10
    if density >= 0.5:
        score += 10
    return max(0, min(score, 100))


def _recommendations(scan_results: dict) -> list[str]:
    classification = scan_results.get("classification", "Unknown")
    obfuscation = scan_results.get("obfuscation") or {}
    recommendations: list[str] = []
    if classification == "Malicious":
        recommendations.append("Isolate and quarantine the file immediately.")
        recommendations.append("Preserve the original sample and this report for incident evidence.")
    elif classification == "Benign":
        recommendations.append("No immediate containment action is required from the model verdict.")
    else:
        recommendations.append("Treat the result as inconclusive until trained-model inference is available.")

    if obfuscation.get("obfuscation_risk_level") == "High":
        recommendations.append("File exhibits high obfuscation or packing; prioritize dynamic analysis in an isolated sandbox.")
    if classification == "Benign" and obfuscation.get("obfuscation_risk_level") == "High":
        recommendations.append("Review manually because a benign verdict with high entropy may indicate packed software or evasive content.")
    return recommendations


def _image_buffer(source_path: str | Path | None):
    if source_path is None:
        return None
    try:
        from piomdf.preprocessing.binary_to_image import binary_to_image, preprocess_for_model

        image = preprocess_for_model(binary_to_image(str(source_path))).convert("L")
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        buffer.seek(0)
        return buffer
    except Exception:
        return None


def _table(data, col_widths, colors, styles, emphasize_last_row: bool = False):
    from reportlab.platypus import Paragraph  # type: ignore
    from reportlab.platypus import Table, TableStyle  # type: ignore

    wrapped = [
        [cell if hasattr(cell, "wrap") else Paragraph(escape(str(cell)), styles["BodyText"]) for cell in row]
        for row in data
    ]
    table = Table(wrapped, colWidths=col_widths, hAlign="LEFT")
    style = [
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#e8eef2")),
        ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#14202a")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#9fb0bd")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]
    if emphasize_last_row:
        style.append(("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#fff2cc")))
    table.setStyle(TableStyle(style))
    return table


def _build_simple_story(scan_results: dict, styles, colors) -> list:
    from reportlab.platypus import Paragraph, Spacer  # type: ignore

    classification = scan_results.get("classification", "Unknown")
    confidence = float(scan_results.get("confidence") or 0.0)
    obfuscation = scan_results.get("obfuscation") or {}
    sha256 = scan_results.get("sha256", "unknown_hash")
    elements = [
        Paragraph("PIOMDF Automated Analysis Report", styles["Title"]),
        Paragraph(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles["Normal"]),
        Spacer(1, 18),
        Paragraph("File Information", styles["Heading2"]),
        _table(
            [
                ["Filename:", scan_results.get("filename", "N/A")],
                ["Size (bytes):", str(scan_results.get("file_size_bytes", "N/A"))],
                ["SHA-256:", sha256],
            ],
            [110, 360],
            colors,
            styles,
        ),
        Spacer(1, 16),
        Paragraph("Classification Results", styles["Heading2"]),
        _table(
            [["Verdict:", classification], ["Confidence:", f"{confidence:.2%}"]],
            [110, 360],
            colors,
            styles,
        ),
        Spacer(1, 16),
        Paragraph("Obfuscation Analysis", styles["Heading2"]),
        _table(
            [
                ["Global Entropy:", f"{obfuscation.get('overall_entropy', 0.0):.4f}"],
                ["Entropy Category:", obfuscation.get("entropy_category", "N/A")],
                ["High Entropy Blocks:", f"{obfuscation.get('high_entropy_blocks', 0)} / {obfuscation.get('total_blocks', 0)}"],
                ["Risk Level:", obfuscation.get("obfuscation_risk_level", "N/A")],
            ],
            [150, 320],
            colors,
            styles,
        ),
        Spacer(1, 16),
        Paragraph("Recommendations", styles["Heading2"]),
    ]
    for recommendation in _recommendations(scan_results):
        elements.append(Paragraph(f"- {escape(recommendation)}", styles["Normal"]))
    return elements


def _build_robust_story(scan_results: dict, styles, colors, source_path: str | Path | None) -> list:
    from reportlab.lib.units import inch  # type: ignore
    from reportlab.platypus import Image as ReportImage  # type: ignore
    from reportlab.platypus import PageBreak, Paragraph, Spacer  # type: ignore

    classification = scan_results.get("classification", "Unknown")
    confidence = float(scan_results.get("confidence") or 0.0)
    obfuscation = scan_results.get("obfuscation") or {}
    total_blocks = int(obfuscation.get("total_blocks") or 0)
    high_blocks = int(obfuscation.get("high_entropy_blocks") or 0)
    density = high_blocks / total_blocks if total_blocks else 0.0
    risk_score = _risk_score(scan_results)
    sha256 = scan_results.get("sha256", "unknown_hash")
    generated = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    elements = [
        Paragraph("PIOMDF Threat Analysis Dossier", styles["Title"]),
        Paragraph("Platform Independent Obfuscated Malware Detection Framework", styles["Italic"]),
        Spacer(1, 12),
        _table(
            [
                ["Generated", generated],
                ["Verdict", classification],
                ["Model Confidence", f"{confidence:.2%}"],
                ["Composite Risk Score", f"{risk_score}/100"],
            ],
            [150, 320],
            colors,
            styles,
            emphasize_last_row=True,
        ),
        Spacer(1, 18),
        Paragraph("Executive Summary", styles["Heading2"]),
        Paragraph(
            (
                f"PIOMDF classified this sample as <b>{escape(str(classification))}</b> with "
                f"<b>{confidence:.2%}</b> confidence. Static entropy analysis reported "
                f"<b>{escape(str(obfuscation.get('entropy_category', 'N/A')))}</b> entropy and "
                f"<b>{escape(str(obfuscation.get('obfuscation_risk_level', 'N/A')))}</b> obfuscation risk."
            ),
            styles["BodyText"],
        ),
        Spacer(1, 14),
        Paragraph("File Identity", styles["Heading2"]),
        _table(
            [
                ["Filename", scan_results.get("filename", "N/A")],
                ["File Size", f"{scan_results.get('file_size_bytes', 'N/A')} bytes"],
                ["SHA-256", sha256],
                ["Model Artifact", scan_results.get("model_path", "N/A")],
            ],
            [130, 390],
            colors,
            styles,
        ),
        Spacer(1, 14),
        Paragraph("Detection Telemetry", styles["Heading2"]),
        _table(
            [
                ["Classification", classification],
                ["Confidence", f"{confidence:.2%}"],
                ["Global Entropy", f"{obfuscation.get('overall_entropy', 0.0):.4f}"],
                ["High-Entropy Density", f"{high_blocks} / {total_blocks} blocks ({density:.2%})"],
                ["Entropy Category", obfuscation.get("entropy_category", "N/A")],
                ["Obfuscation Risk", obfuscation.get("obfuscation_risk_level", "N/A")],
            ],
            [150, 320],
            colors,
            styles,
        ),
        Spacer(1, 14),
        Paragraph("Recommended Analyst Actions", styles["Heading2"]),
    ]
    for index, recommendation in enumerate(_recommendations(scan_results), start=1):
        elements.append(Paragraph(f"{index}. {escape(recommendation)}", styles["BodyText"]))

    image_buffer = _image_buffer(source_path)
    if image_buffer is not None:
        elements.extend(
            [
                PageBreak(),
                Paragraph("Binary Image Evidence", styles["Heading2"]),
                Paragraph(
                    "The grayscale visualization below is generated directly from raw byte values and resized to the model input shape.",
                    styles["BodyText"],
                ),
                Spacer(1, 12),
                ReportImage(image_buffer, width=3.9 * inch, height=3.9 * inch),
            ]
        )
    return elements


def generate_report(
    output_dir: str,
    scan_results: dict,
    report_mode: str = "simple",
    source_path: str | Path | None = None,
) -> str:
    """
    Generate a PDF report containing classification and obfuscation results.

    `report_mode="robust"` adds an executive summary, risk score, richer telemetry,
    and a binary grayscale image when `source_path` is provided.
    """
    if not isinstance(scan_results, dict):
        scan_results = {"filename": str(scan_results), "sha256": "unknown_hash"}
    normalized_mode = report_mode.lower().strip()
    if normalized_mode not in {"simple", "robust"}:
        raise ValueError("report_mode must be either 'simple' or 'robust'.")

    output_path = _output_path(output_dir, scan_results, normalized_mode)

    try:
        from reportlab.lib import colors  # type: ignore
        from reportlab.lib.pagesizes import letter  # type: ignore
        from reportlab.lib.styles import getSampleStyleSheet  # type: ignore
        from reportlab.platypus import SimpleDocTemplate  # type: ignore
    except ImportError:
        _write_fallback_pdf(output_path, scan_results)
        return output_path

    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        rightMargin=42,
        leftMargin=42,
        topMargin=42,
        bottomMargin=42,
    )
    styles = getSampleStyleSheet()
    styles["Title"].textColor = colors.HexColor("#15232f")
    styles["Heading2"].textColor = colors.HexColor("#143d59")

    if normalized_mode == "robust":
        elements = _build_robust_story(scan_results, styles, colors, source_path)
    else:
        elements = _build_simple_story(scan_results, styles, colors)
    doc.build(elements)
    return output_path


def generate_pdf_report(scan_results: dict, output_dir: str, report_mode: str = "simple") -> str:
    """Generate a PDF report using the documented skill function name."""
    return generate_report(output_dir, scan_results, report_mode=report_mode)
