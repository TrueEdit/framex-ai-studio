"""Unit tests for framex.exporters.studio_export module."""

from pathlib import Path
from framex.engines.scriptdoctor import create_demo_storyboard
from framex.exporters.studio_export import (
    export_storyboard_csv,
    export_storyboard_pdf,
    export_storyboard_xlsx,
)


def test_export_storyboard_csv(tmp_path: Path):
    sb = create_demo_storyboard("Podcast Studio Setup")
    csv_path = tmp_path / "storyboard.csv"

    out_file = export_storyboard_csv(sb, str(csv_path))
    assert Path(out_file).exists()
    assert Path(out_file).stat().st_size > 0

    # Verify UTF-8-SIG byte order mark
    with open(out_file, "rb") as f:
        content = f.read()
        assert content.startswith(b"\xef\xbb\xbf")

    # Read back with utf-8-sig
    import csv
    with open(out_file, "r", encoding="utf-8-sig") as f:
        reader = list(csv.DictReader(f))
        assert len(reader) == len(sb.beats)
        assert "Beat Number" in reader[0]
        assert "Visual Direction" in reader[0]


def test_export_storyboard_xlsx(tmp_path: Path):
    import openpyxl

    sb = create_demo_storyboard("Shorts Masterclass")
    xlsx_path = tmp_path / "storyboard.xlsx"

    out_file = export_storyboard_xlsx(sb, str(xlsx_path))
    assert Path(out_file).exists()
    assert Path(out_file).stat().st_size > 0

    # Read workbook back
    wb = openpyxl.load_workbook(out_file)
    assert "Shot-List" in wb.sheetnames
    assert "Retention Audit" in wb.sheetnames

    ws_shots = wb["Shot-List"]
    assert "FrameX AI Studio" in str(ws_shots["A1"].value)

    ws_audit = wb["Retention Audit"]
    assert "Overall Score" in str(ws_audit["A3"].value)


def test_export_storyboard_pdf(tmp_path: Path):
    sb = create_demo_storyboard("Studio Production Workflow")
    pdf_path = tmp_path / "storyboard.pdf"

    out_file = export_storyboard_pdf(sb, str(pdf_path))
    assert Path(out_file).exists()
    assert Path(out_file).stat().st_size > 1000

    # Verify valid PDF header
    with open(out_file, "rb") as f:
        header = f.read(5)
        assert header == b"%PDF-"
