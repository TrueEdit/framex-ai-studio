"""FrameX Studio Exporters.

Production-grade exporters for storyboards, shot-lists, and retention audit reports:
- UTF-8-SIG CSV (universal Excel / Sheets compatibility)
- Styled multi-sheet XLSX (openpyxl with brand colors and metric cards)
- Print-ready formatted PDF report (reportlab with styling and shot tables)
"""

from __future__ import annotations

import csv
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
import requests

from framex import __version__
from framex.engines.scriptdoctor import BeatType, Storyboard


def export_storyboard_csv(storyboard: Storyboard, output_path: str) -> str:
    """Exports a storyboard to UTF-8-SIG CSV for universal spreadsheet support."""
    out_file = Path(output_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "Beat Number",
        "Beat Type",
        "Title",
        "Duration (s)",
        "Shot Type",
        "Visual Direction",
        "Audio Dialogue",
        "Sound FX",
        "B-Roll Tags",
    ]

    with open(out_file, mode="w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for idx, beat in enumerate(storyboard.beats, start=1):
            writer.writerow({
                "Beat Number": idx,
                "Beat Type": beat.beat_type.value,
                "Title": beat.title,
                "Duration (s)": beat.duration_s,
                "Shot Type": beat.shot_type,
                "Visual Direction": beat.visual_direction,
                "Audio Dialogue": beat.audio_dialogue,
                "Sound FX": beat.sound_fx,
                "B-Roll Tags": ", ".join(beat.b_roll_tags),
            })

    return str(out_file.resolve())


def export_storyboard_xlsx(storyboard: Storyboard, output_path: str) -> str:
    """Exports a storyboard to a styled Excel document using openpyxl."""
    import openpyxl
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    wb = openpyxl.Workbook()
    # Sheet 1: Shot-List
    ws = wb.active
    ws.title = "Shot-List"

    # Styling palettes
    header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    header_font = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")

    thin_border = Border(
        left=Side(style="thin", color="CBD5E1"),
        right=Side(style="thin", color="CBD5E1"),
        top=Side(style="thin", color="CBD5E1"),
        bottom=Side(style="thin", color="CBD5E1"),
    )

    beat_colors = {
        BeatType.HOOK.value: PatternFill(start_color="FFE4E6", end_color="FFE4E6", fill_type="solid"),
        BeatType.TENSION.value: PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid"),
        BeatType.VALUE.value: PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid"),
        BeatType.CTA.value: PatternFill(start_color="E0E7FF", end_color="E0E7FF", fill_type="solid"),
    }

    # Title header block
    ws.merge_cells("A1:I1")
    title_cell = ws["A1"]
    title_cell.value = f"FrameX AI Studio - {storyboard.title}"
    title_cell.font = Font(name="Segoe UI", size=14, bold=True, color="0F172A")
    title_cell.alignment = Alignment(vertical="center")
    ws.row_dimensions[1].height = 30

    # Subtitle info
    ws["A2"] = f"Platform: {storyboard.target_platform} | Total Duration: {storyboard.total_duration_s}s"
    ws["A2"].font = Font(name="Segoe UI", size=10, italic=True, color="475569")
    ws.row_dimensions[2].height = 20

    # Headers
    headers = [
        "Beat #", "Beat Type", "Title", "Duration (s)", "Shot Type",
        "Visual Direction", "Audio Dialogue", "Sound FX", "B-Roll Tags"
    ]
    ws.append([])  # Row 3 blank
    ws.append(headers)  # Row 4
    ws.row_dimensions[4].height = 25

    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=4, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = thin_border

    # Data Rows
    for idx, beat in enumerate(storyboard.beats, start=1):
        row_num = 4 + idx
        ws.row_dimensions[row_num].height = 40
        b_type = beat.beat_type.value

        values = [
            idx,
            b_type,
            beat.title,
            beat.duration_s,
            beat.shot_type,
            beat.visual_direction,
            beat.audio_dialogue,
            beat.sound_fx,
            ", ".join(beat.b_roll_tags),
        ]
        ws.append(values)

        for col_idx in range(1, len(headers) + 1):
            c = ws.cell(row=row_num, column=col_idx)
            c.font = Font(name="Segoe UI", size=10)
            c.border = thin_border
            c.alignment = Alignment(vertical="center", wrap_text=True)

            if col_idx == 2 and b_type in beat_colors:
                c.fill = beat_colors[b_type]
                c.font = Font(name="Segoe UI", size=10, bold=True)
                c.alignment = Alignment(horizontal="center", vertical="center")
            elif col_idx in (1, 4):
                c.alignment = Alignment(horizontal="center", vertical="center")

    # Auto-adjust column widths
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            val_str = str(cell.value or "")
            if len(val_str) > max_len and cell.row > 2:
                max_len = len(val_str)
        ws.column_dimensions[col_letter].width = max(12, min(max_len + 4, 45))

    # Sheet 2: Retention Audit
    if storyboard.audit:
        ws_audit = wb.create_sheet(title="Retention Audit")
        ws_audit.merge_cells("A1:D1")
        ws_audit["A1"] = "Retention Engine Audit & Quality Score"
        ws_audit["A1"].font = Font(name="Segoe UI", size=14, bold=True, color="0F172A")
        ws_audit.row_dimensions[1].height = 28

        audit = storyboard.audit
        metrics_rows = [
            ("Overall Score", f"{audit.overall_score} / 100"),
            ("Verdict", audit.verdict),
            ("Hook Score", f"{audit.hook_score} / 30"),
            ("Pacing Score", f"{audit.pacing_score} / 30"),
            ("Shot Variety Score", f"{audit.shot_variety_score} / 20"),
            ("CTA Tightness Score", f"{audit.cta_score} / 20"),
            ("Total Runtime", f"{storyboard.total_duration_s} seconds"),
        ]

        ws_audit.append([])
        for label, val in metrics_rows:
            ws_audit.append([label, val])
            curr_row = ws_audit.max_row
            ws_audit.cell(row=curr_row, column=1).font = Font(bold=True)
            ws_audit.cell(row=curr_row, column=1).border = thin_border
            ws_audit.cell(row=curr_row, column=2).border = thin_border

        ws_audit.append([])
        ws_audit.append(["Recommendations & Action Items:"])
        ws_audit.cell(row=ws_audit.max_row, column=1).font = Font(bold=True, color="DC2626")
        for rec in audit.recommendations:
            ws_audit.append([f"• {rec}"])

        ws_audit.append([])
        ws_audit.append(["Retention Strengths:"])
        ws_audit.cell(row=ws_audit.max_row, column=1).font = Font(bold=True, color="16A34A")
        for s in audit.strengths:
            ws_audit.append([f"✔ {s}"])

        ws_audit.column_dimensions["A"].width = 25
        ws_audit.column_dimensions["B"].width = 50

    out_file = Path(output_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_file)
    return str(out_file.resolve())


def export_storyboard_pdf(storyboard: Storyboard, output_path: str) -> str:
    """Exports a formatted production storyboard and retention report PDF via reportlab."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    out_file = Path(output_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)

    doc = SimpleDocTemplate(
        str(out_file),
        pagesize=letter,
        rightMargin=0.5 * inch,
        leftMargin=0.5 * inch,
        topMargin=0.5 * inch,
        bottomMargin=0.5 * inch,
    )

    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=18,
        leading=22,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "DocSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#64748B"),
        spaceAfter=10,
    )
    cell_style = ParagraphStyle(
        "CellText",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#1E293B"),
    )
    cell_bold = ParagraphStyle(
        "CellBold",
        parent=cell_style,
        fontName="Helvetica-Bold",
        textColor=colors.HexColor("#0F172A"),
    )

    elements: List[Any] = []

    # Header
    elements.append(Paragraph("FRAMEX AI STUDIO | Storyboard & Retention Dossier", subtitle_style))
    elements.append(Paragraph(storyboard.title, title_style))
    elements.append(Paragraph(
        f"<b>Target Platform:</b> {storyboard.target_platform} &nbsp;|&nbsp; "
        f"<b>Total Duration:</b> {storyboard.total_duration_s}s &nbsp;|&nbsp; "
        f"<b>Date:</b> {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        subtitle_style,
    ))
    elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#0284C7"), spaceAfter=12))

    # Audit Box
    if storyboard.audit:
        audit = storyboard.audit
        score_color = colors.HexColor("#16A34A") if audit.passed else colors.HexColor("#DC2626")
        audit_data = [
            [
                Paragraph(f"<b>Overall Score: {audit.overall_score}/100</b>", cell_bold),
                Paragraph(f"<b>Verdict:</b> {audit.verdict}", cell_style),
            ],
            [
                Paragraph(
                    f"Hook: {audit.hook_score}/30 | Pacing: {audit.pacing_score}/30 | "
                    f"Variety: {audit.shot_variety_score}/20 | CTA: {audit.cta_score}/20",
                    cell_style,
                ),
                Paragraph(
                    f"<b>Shots:</b> {len(storyboard.beats)} | <b>Avg Shot:</b> "
                    f"{audit.metrics.get('average_shot_duration_s', 0)}s",
                    cell_style,
                ),
            ],
        ]
        audit_table = Table(audit_data, colWidths=[3.2 * inch, 4.3 * inch])
        audit_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
            ("BOX", (0, 0), (-1, -1), 1, score_color),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        elements.append(audit_table)
        elements.append(Spacer(1, 12))

    # Shot-List Table
    table_headers = [
        Paragraph("<b>#</b>", cell_bold),
        Paragraph("<b>Beat</b>", cell_bold),
        Paragraph("<b>Time</b>", cell_bold),
        Paragraph("<b>Framing</b>", cell_bold),
        Paragraph("<b>Visual Direction</b>", cell_bold),
        Paragraph("<b>Audio / Dialogue</b>", cell_bold),
    ]

    table_rows = [table_headers]
    for idx, b in enumerate(storyboard.beats, start=1):
        table_rows.append([
            Paragraph(str(idx), cell_style),
            Paragraph(f"<b>{b.beat_type.value}</b><br/>{b.title}", cell_style),
            Paragraph(f"{b.duration_s}s", cell_style),
            Paragraph(b.shot_type, cell_style),
            Paragraph(f"{b.visual_direction}<br/><font color='#64748B'>FX: {b.sound_fx}</font>", cell_style),
            Paragraph(b.audio_dialogue, cell_style),
        ])

    shot_table = Table(
        table_rows,
        colWidths=[0.3 * inch, 1.4 * inch, 0.6 * inch, 1.1 * inch, 2.2 * inch, 1.9 * inch],
    )
    shot_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    elements.append(shot_table)

    doc.build(elements)
    return str(out_file.resolve())


def format_timestamp_srt(seconds: float) -> str:
    """Formats seconds to SRT timestamp format: HH:MM:SS,mmm."""
    seconds = max(0.0, float(seconds))
    hrs = int(seconds // 3600)
    rem = seconds % 3600
    mins = int(rem // 60)
    secs = int(rem % 60)
    millis = int(round((rem - int(rem)) * 1000))
    if millis >= 1000:
        millis = 999
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{millis:03d}"


def format_timestamp_vtt(seconds: float) -> str:
    """Formats seconds to WebVTT timestamp format: HH:MM:SS.mmm."""
    seconds = max(0.0, float(seconds))
    hrs = int(seconds // 3600)
    rem = seconds % 3600
    mins = int(rem // 60)
    secs = int(rem % 60)
    millis = int(round((rem - int(rem)) * 1000))
    if millis >= 1000:
        millis = 999
    return f"{hrs:02d}:{mins:02d}:{secs:02d}.{millis:03d}"


def _extract_segment_bounds(seg: Any) -> tuple[float, float, str]:
    """Helper to extract (start_s, end_s, text) from dict or TranscriptSegment object."""
    if hasattr(seg, "start_s") and hasattr(seg, "end_s") and hasattr(seg, "text"):
        return float(seg.start_s), float(seg.end_s), str(seg.text).strip()
    if isinstance(seg, dict):
        start = float(seg.get("start", seg.get("start_s", 0.0)))
        end = float(seg.get("end", seg.get("end_s", 0.0)))
        text = str(seg.get("text", "")).strip()
        return start, end, text
    raise TypeError(f"Unsupported segment type: {type(seg)}")


def export_srt(
    segments: list[dict] | list[Any],
    clip_start: float,
    clip_end: float,
    output_path: str,
) -> str:
    """Exports synchronized SRT subtitles for a specific clip window.

    Filters transcript segments overlapping [clip_start, clip_end], rebases timestamps
    relative to clip_start (starting at 00:00:00,000), and numbers cues sequentially.
    """
    out_file = Path(output_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)

    cue_index = 1
    blocks: list[str] = []

    for seg in segments:
        seg_start, seg_end, text = _extract_segment_bounds(seg)

        # Check overlap with [clip_start, clip_end]
        if seg_end <= clip_start or seg_start >= clip_end:
            continue

        rel_start = max(0.0, seg_start - clip_start)
        rel_end = min(clip_end - clip_start, seg_end - clip_start)

        if rel_end <= rel_start:
            continue

        ts_start = format_timestamp_srt(rel_start)
        ts_end = format_timestamp_srt(rel_end)

        blocks.append(f"{cue_index}\n{ts_start} --> {ts_end}\n{text}")
        cue_index += 1

    content = "\n\n".join(blocks)
    if content:
        content += "\n"

    with open(out_file, mode="w", encoding="utf-8") as f:
        f.write(content)

    return str(out_file.resolve())


def export_vtt(
    segments: list[dict] | list[Any],
    clip_start: float,
    clip_end: float,
    output_path: str,
) -> str:
    """Exports synchronized WebVTT subtitles for a specific clip window.

    Filters transcript segments overlapping [clip_start, clip_end], rebases timestamps
    relative to clip_start (starting at 00:00:00.000), and outputs standard WEBVTT format.
    """
    out_file = Path(output_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)

    cue_index = 1
    blocks: list[str] = ["WEBVTT"]

    for seg in segments:
        seg_start, seg_end, text = _extract_segment_bounds(seg)

        # Check overlap with [clip_start, clip_end]
        if seg_end <= clip_start or seg_start >= clip_end:
            continue

        rel_start = max(0.0, seg_start - clip_start)
        rel_end = min(clip_end - clip_start, seg_end - clip_start)

        if rel_end <= rel_start:
            continue

        ts_start = format_timestamp_vtt(rel_start)
        ts_end = format_timestamp_vtt(rel_end)

        blocks.append(f"{cue_index}\n{ts_start} --> {ts_end}\n{text}")
        cue_index += 1

    content = "\n\n".join(blocks)
    if not content.endswith("\n"):
        content += "\n"

    with open(out_file, mode="w", encoding="utf-8") as f:
        f.write(content)

    return str(out_file.resolve())


def push_to_webhook(
    webhook_url: str,
    event_type: str,
    payload: dict[str, Any],
    timeout: float = 10.0,
) -> tuple[bool, str]:
    """Pushes a standardized event envelope to an external HTTP webhook (e.g. n8n / Notion).

    Standard envelope format:
    {
      "source": "framex-ai-studio",
      "version": "0.1.0",
      "event_type": "<storyboard_generated | clips_extracted>",
      "timestamp_utc": "<ISO-8601 UTC timestamp>",
      "data": { ... }
    }

    Returns (success: bool, status_message: str). Gracefully handles connection errors,
    timeouts, and non-2xx statuses without raising exceptions.
    """
    if not webhook_url or not webhook_url.strip():
        return False, "Webhook delivery skipped: No webhook URL provided."

    envelope = {
        "source": "framex-ai-studio",
        "version": __version__,
        "event_type": event_type,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "data": payload,
    }

    headers = {
        "Content-Type": "application/json",
        "User-Agent": f"FrameX-AI-Studio/{__version__}",
    }

    try:
        response = requests.post(
            webhook_url.strip(),
            json=envelope,
            headers=headers,
            timeout=timeout,
        )
        if 200 <= response.status_code < 300:
            return True, f"Webhook delivered (HTTP {response.status_code})"
        return False, f"Webhook failed with HTTP {response.status_code}: {response.text[:200]}"
    except requests.exceptions.Timeout:
        return False, f"Webhook delivery timed out after {timeout:.1f}s connecting to {webhook_url}"
    except requests.exceptions.ConnectionError as exc:
        return False, f"Webhook connection failed to {webhook_url}: {exc}"
    except Exception as exc:
        return False, f"Webhook delivery error: {exc}"


