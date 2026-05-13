"""Streamlit analyst interface for PIOMDF."""

from __future__ import annotations

import os
import tempfile
import json
from html import escape

from piomdf.detection.predictor import DEFAULT_MODEL_PATH, load_detection_model, scan_binary
from piomdf.interface.history import ScanHistoryError, fetch_recent_scans, is_history_configured, record_scan
from piomdf.preprocessing.binary_to_image import binary_to_image
from piomdf.reporting.pdf_report import generate_report


def app_title() -> str:
    return "PIOMDF Interface"


def streamlit_command() -> str:
    """Return the command used to launch the analyst interface."""
    return "streamlit run app.py"


def _fallback_scan(tmp_path: str, filename: str) -> dict:
    from piomdf.analysis.obfuscation import analyze_obfuscation
    from piomdf.preprocessing.binary_to_image import compute_sha256

    return {
        "filename": filename,
        "file_size_bytes": os.path.getsize(tmp_path),
        "sha256": compute_sha256(tmp_path),
        "classification": "Unknown",
        "confidence": 0.0,
        "obfuscation": analyze_obfuscation(tmp_path),
    }


def _render_scan_history(st) -> None:
    st.subheader("Recent Scans")
    if not is_history_configured():
        st.info("Scan history is not configured. Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY or SUPABASE_ANON_KEY.")
        return

    try:
        rows = fetch_recent_scans(limit=50)
    except ScanHistoryError as exc:
        st.error(str(exc))
        return

    if not rows:
        st.info("No scan history records found.")
        return

    st.dataframe(rows, use_container_width=True, hide_index=True)


def _risk_score(scan_results: dict) -> int:
    obfuscation = scan_results.get("obfuscation") or {}
    confidence = float(scan_results.get("confidence") or 0.0)
    total_blocks = int(obfuscation.get("total_blocks") or 0)
    high_blocks = int(obfuscation.get("high_entropy_blocks") or 0)
    density = high_blocks / total_blocks if total_blocks else 0.0
    score = int(confidence * 55)
    if scan_results.get("classification") == "Malicious":
        score += 25
    elif scan_results.get("classification") == "Unknown":
        score += 10
    if float(obfuscation.get("overall_entropy") or 0.0) >= 7.5:
        score += 10
    if density >= 0.5:
        score += 10
    return max(0, min(score, 100))


def _short_hash(value: str) -> str:
    return f"{value[:12]}...{value[-12:]}" if len(value) > 28 else value


def _inject_console_css(st) -> None:
    st.markdown(
        """
        <style>
        .stApp {
            background:
                radial-gradient(circle at top left, rgba(0, 194, 168, 0.14), transparent 28rem),
                linear-gradient(135deg, #071014 0%, #0b1318 45%, #11161d 100%);
            color: #d7fbea;
        }
        [data-testid="stSidebar"] {
            background: #090f14;
            border-right: 1px solid rgba(54, 211, 153, 0.24);
        }
        .block-container {
            padding-top: 1.4rem;
            max-width: 1380px;
        }
        h1, h2, h3 {
            color: #e8fff7;
            letter-spacing: 0;
        }
        .piomdf-hero {
            border: 1px solid rgba(54, 211, 153, 0.34);
            background:
                linear-gradient(90deg, rgba(54, 211, 153, 0.10) 1px, transparent 1px),
                linear-gradient(0deg, rgba(54, 211, 153, 0.08) 1px, transparent 1px),
                linear-gradient(135deg, rgba(10, 22, 27, 0.96), rgba(16, 24, 32, 0.92));
            background-size: 28px 28px, 28px 28px, auto;
            padding: 18px 20px;
            border-radius: 8px;
            margin-bottom: 14px;
            box-shadow: 0 0 34px rgba(0, 194, 168, 0.10);
        }
        .piomdf-title {
            font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
            font-size: 30px;
            font-weight: 800;
            color: #eafff8;
            margin: 0;
        }
        .piomdf-subtitle {
            color: #8debd5;
            font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
            margin-top: 4px;
            font-size: 13px;
        }
        .piomdf-strip {
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 10px;
            margin: 12px 0 14px;
        }
        .piomdf-tile {
            border: 1px solid rgba(127, 219, 202, 0.22);
            background: rgba(4, 12, 16, 0.72);
            border-radius: 8px;
            padding: 12px;
            min-height: 74px;
        }
        .piomdf-label {
            color: #9fb6bd;
            font-size: 11px;
            text-transform: uppercase;
            font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
        }
        .piomdf-value {
            color: #f2fffb;
            font-size: 20px;
            font-weight: 750;
            margin-top: 5px;
            overflow-wrap: anywhere;
        }
        .piomdf-danger { color: #ff5c70; }
        .piomdf-safe { color: #58e39f; }
        .piomdf-warn { color: #ffd166; }
        .piomdf-terminal {
            border: 1px solid rgba(54, 211, 153, 0.22);
            background: rgba(2, 8, 10, 0.78);
            border-radius: 8px;
            padding: 12px 14px;
            font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
            font-size: 13px;
            color: #bdfce9;
            overflow-wrap: anywhere;
        }
        .piomdf-terminal span {
            color: #ffd166;
        }
        .piomdf-upload-dock {
            border: 1px solid rgba(127, 219, 202, 0.24);
            background:
                linear-gradient(135deg, rgba(7, 18, 23, 0.94), rgba(14, 25, 32, 0.86)),
                radial-gradient(circle at 90% 10%, rgba(255, 209, 102, 0.10), transparent 16rem);
            border-radius: 8px;
            padding: 16px;
            margin-bottom: 14px;
        }
        .piomdf-upload-dock .dock-title {
            color: #eafff8;
            font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
            font-weight: 800;
            font-size: 16px;
            margin-bottom: 5px;
        }
        .piomdf-upload-dock .dock-copy {
            color: #a8c8c2;
            font-size: 13px;
            margin: 0;
        }
        .piomdf-timeline {
            border: 1px solid rgba(54, 211, 153, 0.28);
            border-radius: 8px;
            background: rgba(3, 10, 13, 0.74);
            padding: 14px;
            margin: 10px 0 14px;
        }
        .piomdf-timeline-title {
            display: flex;
            justify-content: space-between;
            gap: 12px;
            color: #eafff8;
            font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
            font-size: 13px;
            text-transform: uppercase;
            margin-bottom: 12px;
        }
        .piomdf-timeline-grid {
            display: grid;
            grid-template-columns: repeat(6, minmax(0, 1fr));
            gap: 8px;
        }
        .piomdf-step {
            position: relative;
            min-height: 112px;
            border: 1px solid rgba(127, 219, 202, 0.16);
            background: linear-gradient(180deg, rgba(9, 20, 26, 0.92), rgba(3, 10, 13, 0.88));
            border-radius: 8px;
            padding: 10px;
            overflow: hidden;
        }
        .piomdf-step::before {
            content: "";
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            height: 2px;
            background: #36d399;
            opacity: 0.85;
        }
        .piomdf-step.warn::before { background: #ffd166; }
        .piomdf-step.fail::before { background: #ff5c70; }
        .piomdf-step-index {
            color: #36d399;
            font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
            font-size: 11px;
        }
        .piomdf-step.warn .piomdf-step-index { color: #ffd166; }
        .piomdf-step.fail .piomdf-step-index { color: #ff5c70; }
        .piomdf-step-title {
            color: #f2fffb;
            font-weight: 800;
            margin-top: 6px;
            font-size: 14px;
        }
        .piomdf-step-detail {
            color: #9fb6bd;
            margin-top: 6px;
            font-size: 12px;
            line-height: 1.35;
            overflow-wrap: anywhere;
        }
        .piomdf-step-status {
            display: inline-block;
            margin-top: 9px;
            padding: 3px 6px;
            border: 1px solid rgba(54, 211, 153, 0.28);
            border-radius: 999px;
            color: #bdfce9;
            font-size: 10px;
            font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
        }
        .piomdf-dashboard-grid {
            display: grid;
            grid-template-columns: 1.15fr 0.85fr;
            gap: 12px;
            margin: 12px 0 14px;
        }
        .piomdf-panel {
            border: 1px solid rgba(127, 219, 202, 0.20);
            background: linear-gradient(180deg, rgba(7, 16, 21, 0.88), rgba(3, 10, 13, 0.78));
            border-radius: 8px;
            padding: 14px;
            min-height: 190px;
        }
        .piomdf-panel-title {
            display: flex;
            justify-content: space-between;
            gap: 10px;
            color: #eafff8;
            font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
            font-size: 13px;
            text-transform: uppercase;
            margin-bottom: 12px;
        }
        .piomdf-spark-row {
            margin: 10px 0;
        }
        .piomdf-spark-head {
            display: flex;
            justify-content: space-between;
            color: #a8c8c2;
            font-size: 12px;
            font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
            margin-bottom: 5px;
        }
        .piomdf-spark-track {
            height: 9px;
            border-radius: 999px;
            background: rgba(127, 219, 202, 0.12);
            overflow: hidden;
        }
        .piomdf-spark-fill {
            height: 100%;
            border-radius: 999px;
            background: linear-gradient(90deg, #36d399, #ffd166, #ff5c70);
            box-shadow: 0 0 16px rgba(54, 211, 153, 0.30);
        }
        .piomdf-orbit {
            position: relative;
            min-height: 210px;
            border: 1px solid rgba(54, 211, 153, 0.14);
            border-radius: 8px;
            background:
                radial-gradient(circle at 50% 50%, rgba(54, 211, 153, 0.16), transparent 2px),
                radial-gradient(circle at 50% 50%, rgba(54, 211, 153, 0.10), transparent 82px),
                rgba(1, 7, 9, 0.55);
            overflow: hidden;
        }
        .piomdf-orbit-node {
            position: absolute;
            transform: translate(-50%, -50%);
            border: 1px solid rgba(54, 211, 153, 0.36);
            background: rgba(5, 15, 20, 0.94);
            color: #eafff8;
            border-radius: 999px;
            padding: 7px 9px;
            font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
            font-size: 11px;
            white-space: nowrap;
            box-shadow: 0 0 18px rgba(54, 211, 153, 0.14);
        }
        .piomdf-orbit-node.core {
            border-color: rgba(255, 209, 102, 0.72);
            color: #ffd166;
            font-weight: 800;
            font-size: 12px;
        }
        .piomdf-settings-grid {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 10px;
            margin-top: 10px;
        }
        div[data-testid="stMetric"] {
            background: rgba(5, 15, 20, 0.74);
            border: 1px solid rgba(127, 219, 202, 0.18);
            border-radius: 8px;
            padding: 12px;
        }
        .stButton > button, .stDownloadButton > button {
            border-radius: 6px;
            border: 1px solid rgba(54, 211, 153, 0.48);
            background: #0d241f;
            color: #eafff8;
            font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
        }
        .stButton > button:hover, .stDownloadButton > button:hover {
            border-color: #ffd166;
            color: #ffd166;
        }
        @media (max-width: 900px) {
            .piomdf-strip { grid-template-columns: repeat(2, minmax(0, 1fr)); }
            .piomdf-timeline-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
            .piomdf-dashboard-grid { grid-template-columns: 1fr; }
            .piomdf-settings-grid { grid-template-columns: 1fr; }
            .piomdf-title { font-size: 24px; }
        }
        @media (max-width: 560px) {
            .piomdf-strip { grid-template-columns: 1fr; }
            .piomdf-timeline-grid { grid-template-columns: 1fr; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _render_console_header(st) -> None:
    st.markdown(
        """
        <div class="piomdf-hero">
          <p class="piomdf-title">PIOMDF Analyst Console</p>
          <div class="piomdf-subtitle">binary-image inference // entropy telemetry // report dossier</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_result_tiles(st, scan_results: dict) -> None:
    classification = scan_results.get("classification", "Unknown")
    css_class = "piomdf-danger" if classification == "Malicious" else "piomdf-safe" if classification == "Benign" else "piomdf-warn"
    obfuscation = scan_results.get("obfuscation") or {}
    st.markdown(
        f"""
        <div class="piomdf-strip">
          <div class="piomdf-tile"><div class="piomdf-label">Verdict</div><div class="piomdf-value {css_class}">{escape(classification)}</div></div>
          <div class="piomdf-tile"><div class="piomdf-label">Confidence</div><div class="piomdf-value">{float(scan_results.get("confidence") or 0.0):.2%}</div></div>
          <div class="piomdf-tile"><div class="piomdf-label">Risk Score</div><div class="piomdf-value piomdf-warn">{_risk_score(scan_results)}/100</div></div>
          <div class="piomdf-tile"><div class="piomdf-label">Obfuscation</div><div class="piomdf-value">{escape(str(obfuscation.get("obfuscation_risk_level", "N/A")))}</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_upload_dock(st) -> None:
    st.markdown(
        """
        <div class="piomdf-upload-dock">
          <div class="dock-title">Sample Intake Dock</div>
          <p class="dock-copy">Drop a PE, ELF, APK, or raw binary sample to launch byte-image conversion, VGG16 inference, entropy telemetry, and report generation.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_analysis_timeline(st, events: list[dict[str, str]]) -> None:
    event_cards = []
    for index, event in enumerate(events, start=1):
        state = event.get("state", "ok")
        css_state = "warn" if state == "warn" else "fail" if state == "fail" else "ok"
        event_cards.append(
            (
                f'<div class="piomdf-step {css_state}">'
                f'<div class="piomdf-step-index">{index:02d} // {escape(event.get("status", "complete").upper())}</div>'
                f'<div class="piomdf-step-title">{escape(event.get("title", "Stage"))}</div>'
                f'<div class="piomdf-step-detail">{escape(event.get("detail", ""))}</div>'
                f'<div class="piomdf-step-status">{escape(event.get("channel", "pipeline"))}</div>'
                "</div>"
            )
        )
    st.markdown(
        (
            '<div class="piomdf-timeline">'
            '<div class="piomdf-timeline-title">'
            "<span>Execution Timeline</span>"
            f"<span>{len(events)} stages resolved</span>"
            "</div>"
            f'<div class="piomdf-timeline-grid">{"".join(event_cards)}</div>'
            "</div>"
        ),
        unsafe_allow_html=True,
    )


def _render_signal_dashboard(st, scan_results: dict) -> None:
    obfuscation = scan_results.get("obfuscation") or {}
    total_blocks = int(obfuscation.get("total_blocks") or 0)
    high_blocks = int(obfuscation.get("high_entropy_blocks") or 0)
    density = high_blocks / total_blocks if total_blocks else 0.0
    entropy = float(obfuscation.get("overall_entropy") or 0.0)
    signals = [
        ("Model confidence", float(scan_results.get("confidence") or 0.0)),
        ("Entropy pressure", min(entropy / 8.0, 1.0)),
        ("High-block density", min(density, 1.0)),
        ("Composite risk", _risk_score(scan_results) / 100),
    ]
    rows = []
    for label, value in signals:
        rows.append(
            (
                '<div class="piomdf-spark-row">'
                f'<div class="piomdf-spark-head"><span>{escape(label)}</span><span>{value:.2%}</span></div>'
                '<div class="piomdf-spark-track">'
                f'<div class="piomdf-spark-fill" style="width:{value * 100:.1f}%"></div>'
                "</div></div>"
            )
        )
    st.markdown(
        (
            '<div class="piomdf-panel">'
            '<div class="piomdf-panel-title"><span>Signal Matrix</span><span>live scan</span></div>'
            f'{"".join(rows)}'
            "</div>"
        ),
        unsafe_allow_html=True,
    )


def _render_orbit_summary(st, scan_results: dict) -> None:
    classification = scan_results.get("classification", "Unknown")
    obfuscation = scan_results.get("obfuscation") or {}
    nodes = [
        ("sample", "50%", "50%", "core"),
        (classification, "50%", "18%", ""),
        (f"{float(scan_results.get('confidence') or 0.0):.1%}", "82%", "38%", ""),
        (str(obfuscation.get("entropy_category", "N/A")), "75%", "76%", ""),
        (str(obfuscation.get("obfuscation_risk_level", "N/A")), "26%", "76%", ""),
        (_short_hash(str(scan_results.get("sha256", ""))), "18%", "38%", ""),
    ]
    node_html = "".join(
        f'<div class="piomdf-orbit-node {css}" style="left:{x};top:{y};">{escape(label)}</div>'
        for label, x, y, css in nodes
    )
    st.markdown(
        (
            '<div class="piomdf-panel">'
            '<div class="piomdf-panel-title"><span>Threat Orbit</span><span>sample graph</span></div>'
            f'<div class="piomdf-orbit">{node_html}</div>'
            "</div>"
        ),
        unsafe_allow_html=True,
    )


def _render_force_graph(st, scan_results: dict) -> None:
    import streamlit.components.v1 as components

    obfuscation = scan_results.get("obfuscation") or {}
    nodes = [
        {"id": "sample", "label": "sample", "group": "core"},
        {"id": "verdict", "label": str(scan_results.get("classification", "Unknown")), "group": "verdict"},
        {"id": "confidence", "label": f"{float(scan_results.get('confidence') or 0.0):.2%}", "group": "model"},
        {"id": "entropy", "label": str(obfuscation.get("entropy_category", "N/A")), "group": "static"},
        {"id": "risk", "label": str(obfuscation.get("obfuscation_risk_level", "N/A")), "group": "static"},
        {"id": "sha", "label": _short_hash(str(scan_results.get("sha256", ""))), "group": "identity"},
        {"id": "report", "label": "report", "group": "output"},
    ]
    links = [
        {"source": "sample", "target": "verdict"},
        {"source": "sample", "target": "confidence"},
        {"source": "sample", "target": "entropy"},
        {"source": "sample", "target": "risk"},
        {"source": "sample", "target": "sha"},
        {"source": "verdict", "target": "report"},
        {"source": "risk", "target": "report"},
    ]
    graph_data = json.dumps({"nodes": nodes, "links": links})
    components.html(
        f"""
        <div id="graph" style="height:360px;background:#02080a;border:1px solid rgba(54,211,153,.28);border-radius:8px;overflow:hidden;"></div>
        <script>
        const data = {graph_data};
        const root = document.getElementById("graph");
        const width = root.clientWidth || 900;
        const height = 360;
        const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
        svg.setAttribute("width", width);
        svg.setAttribute("height", height);
        svg.style.background = "radial-gradient(circle at 50% 50%, rgba(54,211,153,.10), transparent 190px)";
        root.appendChild(svg);
        const colors = {{core:"#ffd166", verdict:"#ff5c70", model:"#36d399", static:"#8debd5", identity:"#c4b5fd", output:"#f2fffb"}};
        data.nodes.forEach((n, i) => {{
          const angle = (Math.PI * 2 * i) / data.nodes.length;
          n.x = width / 2 + Math.cos(angle) * (i === 0 ? 0 : Math.min(width, height) * .31);
          n.y = height / 2 + Math.sin(angle) * (i === 0 ? 0 : Math.min(width, height) * .31);
          n.vx = 0; n.vy = 0;
        }});
        const byId = Object.fromEntries(data.nodes.map(n => [n.id, n]));
        function line(x1,y1,x2,y2) {{
          const el = document.createElementNS(svg.namespaceURI, "line");
          el.setAttribute("x1", x1); el.setAttribute("y1", y1);
          el.setAttribute("x2", x2); el.setAttribute("y2", y2);
          el.setAttribute("stroke", "rgba(141,235,213,.33)");
          el.setAttribute("stroke-width", "1.2");
          return el;
        }}
        function draw() {{
          svg.replaceChildren();
          data.links.forEach(l => svg.appendChild(line(byId[l.source].x, byId[l.source].y, byId[l.target].x, byId[l.target].y)));
          data.nodes.forEach(n => {{
            const g = document.createElementNS(svg.namespaceURI, "g");
            const c = document.createElementNS(svg.namespaceURI, "circle");
            c.setAttribute("cx", n.x); c.setAttribute("cy", n.y);
            c.setAttribute("r", n.id === "sample" ? 28 : 22);
            c.setAttribute("fill", "rgba(5,15,20,.94)");
            c.setAttribute("stroke", colors[n.group] || "#8debd5");
            c.setAttribute("stroke-width", n.id === "sample" ? "2.4" : "1.5");
            const t = document.createElementNS(svg.namespaceURI, "text");
            t.setAttribute("x", n.x); t.setAttribute("y", n.y + 4);
            t.setAttribute("text-anchor", "middle");
            t.setAttribute("fill", colors[n.group] || "#eafff8");
            t.setAttribute("font-family", "ui-monospace, Menlo, Consolas, monospace");
            t.setAttribute("font-size", "10");
            t.textContent = n.label;
            g.appendChild(c); g.appendChild(t); svg.appendChild(g);
          }});
        }}
        function tick() {{
          for (let i = 0; i < data.nodes.length; i++) {{
            for (let j = i + 1; j < data.nodes.length; j++) {{
              const a = data.nodes[i], b = data.nodes[j];
              const dx = b.x - a.x, dy = b.y - a.y;
              const d2 = Math.max(dx*dx + dy*dy, 1200);
              const f = 120 / d2;
              if (a.id !== "sample") {{ a.vx -= dx * f; a.vy -= dy * f; }}
              if (b.id !== "sample") {{ b.vx += dx * f; b.vy += dy * f; }}
            }}
          }}
          data.links.forEach(l => {{
            const a = byId[l.source], b = byId[l.target];
            const dx = b.x - a.x, dy = b.y - a.y;
            const dist = Math.sqrt(dx*dx + dy*dy) || 1;
            const f = (dist - 118) * .003;
            if (a.id !== "sample") {{ a.vx += dx * f; a.vy += dy * f; }}
            if (b.id !== "sample") {{ b.vx -= dx * f; b.vy -= dy * f; }}
          }});
          data.nodes.forEach(n => {{
            if (n.id === "sample") {{ n.x = width/2; n.y = height/2; return; }}
            n.vx *= .88; n.vy *= .88;
            n.x = Math.max(34, Math.min(width - 34, n.x + n.vx));
            n.y = Math.max(34, Math.min(height - 34, n.y + n.vy));
          }});
          draw();
          requestAnimationFrame(tick);
        }}
        tick();
        </script>
        """,
        height=380,
    )


def main() -> None:
    import streamlit as st

    st.set_page_config(page_title="PIOMDF Analyst Interface", layout="wide")
    _inject_console_css(st)

    @st.cache_resource
    def load_cached_detection_model():
        return load_detection_model()

    _render_console_header(st)

    st.session_state.setdefault("report_mode", "Robust")

    model = None
    model_error = None
    try:
        model = load_cached_detection_model()
    except Exception as exc:
        model_error = exc

    dashboard_tab, history_tab, settings_tab = st.tabs(["Dashboard", "Scan History", "Settings"])

    with history_tab:
        _render_scan_history(st)

    with settings_tab:
        st.subheader("Console Settings")
        st.session_state["report_mode"] = st.radio(
            "Report Profile",
            ["Robust", "Simple"],
            index=0 if st.session_state["report_mode"] == "Robust" else 1,
            horizontal=True,
        )
        model_state = "Loaded" if model is not None else "Unavailable"
        model_detail = str(DEFAULT_MODEL_PATH) if model is not None else str(model_error)
        st.markdown(
            f"""
            <div class="piomdf-settings-grid">
              <div class="piomdf-tile"><div class="piomdf-label">Model State</div><div class="piomdf-value">{escape(model_state)}</div></div>
              <div class="piomdf-tile"><div class="piomdf-label">Report Profile</div><div class="piomdf-value">{escape(st.session_state["report_mode"])}</div></div>
              <div class="piomdf-tile"><div class="piomdf-label">History Backend</div><div class="piomdf-value">{'Supabase' if is_history_configured() else 'Local Only'}</div></div>
            </div>
            <div class="piomdf-terminal"><span>model</span> {escape(model_detail)}</div>
            """,
            unsafe_allow_html=True,
        )

    with dashboard_tab:
        report_mode = st.session_state["report_mode"]
        _render_upload_dock(st)
        st.subheader("Manual Binary Upload")
        uploaded_file = st.file_uploader("Upload binary file (PE, ELF, APK)", type=None)

        if uploaded_file is None:
            st.markdown(
                """
                <div class="piomdf-dashboard-grid">
                  <div class="piomdf-panel"><div class="piomdf-panel-title"><span>Awaiting Sample</span><span>standby</span></div><div class="piomdf-terminal"><span>pipeline</span> Upload a binary sample to activate the scan dashboard, timeline, signal graphs, and report export.</div></div>
                  <div class="piomdf-panel"><div class="piomdf-panel-title"><span>System Posture</span><span>ready</span></div><div class="piomdf-orbit"><div class="piomdf-orbit-node core" style="left:50%;top:50%;">PIOMDF</div><div class="piomdf-orbit-node" style="left:50%;top:20%;">image</div><div class="piomdf-orbit-node" style="left:78%;top:62%;">model</div><div class="piomdf-orbit-node" style="left:22%;top:62%;">entropy</div></div></div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            return

        timeline_events = [
            {
                "title": "Sample Intake",
                "detail": f"{uploaded_file.name} staged in isolated temporary storage.",
                "status": "complete",
                "channel": "upload",
            }
        ]

        with tempfile.NamedTemporaryFile(delete=False) as tmp_file:
            tmp_file.write(uploaded_file.getbuffer())
            tmp_path = tmp_file.name

        try:
            if model is None:
                st.warning(f"Trained model could not be loaded: {model_error}")

            st.info("Running Preprocessing (Binary-to-Image)...")
            raw_image = binary_to_image(tmp_path)
            timeline_events.append(
                {
                    "title": "Byte Image",
                    "detail": f"Raw bytes rendered as a {raw_image.width}x{raw_image.height} grayscale matrix.",
                    "status": "complete",
                    "channel": "preprocess",
                }
            )

            st.info("Running PIOMDF analysis...")
            if model is not None:
                scan_results = scan_binary(tmp_path, model=model)
                timeline_events.append(
                    {
                        "title": "Model Inference",
                        "detail": f"Trained PIOMDF model returned {scan_results['classification']} at {scan_results['confidence']:.2%}.",
                        "status": "complete",
                        "channel": "vgg16",
                    }
                )
            else:
                scan_results = _fallback_scan(tmp_path, uploaded_file.name)
                timeline_events.append(
                    {
                        "title": "Fallback Analysis",
                        "detail": "Trained model unavailable; metadata and entropy analysis completed without verdict inference.",
                        "status": "degraded",
                        "channel": "heuristic",
                        "state": "warn",
                    }
                )
            scan_results["filename"] = uploaded_file.name
            obf_for_timeline = scan_results.get("obfuscation") or {}
            timeline_events.append(
                {
                    "title": "Entropy Telemetry",
                    "detail": (
                        f"{obf_for_timeline.get('entropy_category', 'N/A')} entropy, "
                        f"{obf_for_timeline.get('obfuscation_risk_level', 'N/A')} obfuscation risk."
                    ),
                    "status": "complete",
                    "channel": "static",
                    "state": "warn" if obf_for_timeline.get("obfuscation_risk_level") == "High" else "ok",
                }
            )

            history_key = f"{scan_results['sha256']}:{scan_results['classification']}:{scan_results['confidence']}"
            if st.session_state.get("last_saved_scan_history_key") != history_key:
                try:
                    if record_scan(scan_results):
                        st.session_state["last_saved_scan_history_key"] = history_key
                        timeline_events.append(
                            {
                                "title": "History Sync",
                                "detail": "Scan summary persisted to Supabase history.",
                                "status": "complete",
                                "channel": "supabase",
                            }
                        )
                    else:
                        timeline_events.append(
                            {
                                "title": "History Sync",
                                "detail": "Supabase history is not configured; local analysis continued.",
                                "status": "skipped",
                                "channel": "supabase",
                                "state": "warn",
                            }
                        )
                except ScanHistoryError as exc:
                    timeline_events.append(
                        {
                            "title": "History Sync",
                            "detail": str(exc),
                            "status": "failed",
                            "channel": "supabase",
                            "state": "fail",
                        }
                    )
            else:
                timeline_events.append(
                    {
                        "title": "History Sync",
                        "detail": "Duplicate rerun detected; existing scan history entry reused.",
                        "status": "cached",
                        "channel": "session",
                    }
                )
            timeline_events.append(
                {
                    "title": "Report Ready",
                    "detail": f"{report_mode} PDF export is armed with current scan evidence.",
                    "status": "ready",
                    "channel": "report",
                }
            )

            st.success("Analysis Complete!")
            _render_analysis_timeline(st, timeline_events)
            _render_result_tiles(st, scan_results)

            graph_left, graph_right = st.columns([1.1, 0.9])
            with graph_left:
                _render_signal_dashboard(st, scan_results)
            with graph_right:
                _render_orbit_summary(st, scan_results)

            overview_tab, evidence_tab, telemetry_tab, graph_tab, report_tab = st.tabs(
                ["Overview", "Binary Image", "Telemetry", "Force Graph", "Report"]
            )

            with overview_tab:
                left, right = st.columns([1.25, 1])
                with left:
                    st.markdown(
                        f"""
                        <div class="piomdf-terminal">
                        <span>sample</span> {escape(uploaded_file.name)}<br>
                        <span>size</span> {scan_results['file_size_bytes']} bytes<br>
                        <span>sha256</span> {escape(scan_results['sha256'])}<br>
                        <span>model</span> {escape(str(scan_results.get('model_path', 'fallback-analysis')))}
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                with right:
                    st.metric("Verdict", scan_results["classification"])
                    st.metric("Confidence", f"{scan_results['confidence']:.2%}")

            with evidence_tab:
                image_col, hash_col = st.columns([1, 1])
                with image_col:
                    st.image(raw_image, caption=f"Raw grayscale byte image ({raw_image.width}x{raw_image.height})", use_container_width=True)
                with hash_col:
                    st.subheader("Evidence Fingerprint")
                    st.code(scan_results["sha256"], language="text")
                    st.metric("Rendered Width", raw_image.width)
                    st.metric("Rendered Height", raw_image.height)

            with telemetry_tab:
                obf_results = scan_results["obfuscation"]
                metric_cols = st.columns(4)
                metric_cols[0].metric("Global Entropy", f"{obf_results['overall_entropy']:.4f}")
                metric_cols[1].metric("Entropy Class", obf_results["entropy_category"])
                metric_cols[2].metric("High Blocks", f"{obf_results['high_entropy_blocks']} / {obf_results['total_blocks']}")
                metric_cols[3].metric("Risk", obf_results["obfuscation_risk_level"])
                total_blocks = int(obf_results.get("total_blocks") or 0)
                density = (int(obf_results.get("high_entropy_blocks") or 0) / total_blocks) if total_blocks else 0.0
                st.progress(min(density, 1.0), text=f"High-entropy block density: {density:.2%}")

            with graph_tab:
                st.subheader("Force Relationship Graph")
                _render_force_graph(st, scan_results)

            with report_tab:
                st.subheader("Report Export")
                st.write(f"Selected profile: **{report_mode}**")
                if st.button("Generate PDF Report"):
                    report_path = generate_report(
                        "reports",
                        scan_results,
                        report_mode=report_mode.lower(),
                        source_path=tmp_path,
                    )
                    with open(report_path, "rb") as pdf_file:
                        st.download_button(
                            label=f"Download {_short_hash(scan_results['sha256'])} PDF",
                            data=pdf_file,
                            file_name=os.path.basename(report_path),
                            mime="application/pdf",
                        )
        finally:
            os.remove(tmp_path)


if __name__ == "__main__":
    main()
