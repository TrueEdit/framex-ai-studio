"""Unit tests for framex.exporters.studio_export module."""

from pathlib import Path
from framex.engines.scriptdoctor import create_demo_storyboard
from framex.exporters.studio_export import (
    export_srt,
    export_storyboard_csv,
    export_storyboard_pdf,
    export_storyboard_xlsx,
    export_vtt,
    push_to_webhook,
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


def test_export_srt(tmp_path: Path):
    segments = [
        {"start_s": 0.0, "end_s": 5.0, "text": "Before window"},
        {"start_s": 10.0, "end_s": 15.5, "text": "First in-window segment"},
        {"start_s": 16.0, "end_s": 22.0, "text": "Second in-window segment"},
        {"start_s": 30.0, "end_s": 35.0, "text": "After window"},
    ]
    srt_path = tmp_path / "clip.srt"

    out = export_srt(segments, clip_start=10.0, clip_end=25.0, output_path=str(srt_path))
    assert Path(out).exists()
    assert Path(out).stat().st_size > 0

    with open(out, "r", encoding="utf-8") as f:
        content = f.read()

    # Verify segments outside [10.0, 25.0] are filtered out
    assert "Before window" not in content
    assert "After window" not in content
    assert "First in-window segment" in content
    assert "Second in-window segment" in content

    # Verify rebased timestamp starting at 00:00:00,000
    assert "00:00:00,000 --> 00:00:05,500" in content
    assert "00:00:06,000 --> 00:00:12,000" in content

    # Verify cue indexing
    lines = [line.strip() for line in content.strip().split("\n") if line.strip()]
    assert lines[0] == "1"


def test_export_vtt(tmp_path: Path):
    segments = [
        {"start_s": 5.0, "end_s": 9.0, "text": "Outside clip"},
        {"start": 10.0, "end": 14.25, "text": "First rebased line"},
        {"start": 14.5, "end": 20.0, "text": "Second rebased line"},
        {"start": 25.0, "end": 30.0, "text": "Outside clip end"},
    ]
    vtt_path = tmp_path / "clip.vtt"

    out = export_vtt(segments, clip_start=10.0, clip_end=22.0, output_path=str(vtt_path))
    assert Path(out).exists()
    assert Path(out).stat().st_size > 0

    with open(out, "r", encoding="utf-8") as f:
        content = f.read()

    # Verify WEBVTT header
    assert content.startswith("WEBVTT")

    # Verify outside segments filtered
    assert "Outside clip" not in content

    # Verify rebased dot-separated timestamps
    assert "00:00:00.000 --> 00:00:04.250" in content
    assert "00:00:04.500 --> 00:00:10.000" in content


from unittest.mock import MagicMock, patch
import requests


def test_push_to_webhook_success():
    mock_resp = MagicMock()
    mock_resp.status_code = 200

    with patch("requests.post", return_value=mock_resp) as mock_post:
        success, msg = push_to_webhook(
            "http://localhost:5678/webhook/test",
            "storyboard_generated",
            {"topic": "Testing", "scenes": [{"title": "Scene 1"}]},
        )
        assert success is True
        assert "HTTP 200" in msg

        # Inspect envelope
        mock_post.assert_called_once()
        call_kwargs = mock_post.call_args.kwargs
        json_body = call_kwargs["json"]
        assert json_body["source"] == "framex-ai-studio"
        assert json_body["event_type"] == "storyboard_generated"
        assert "timestamp_utc" in json_body
        assert json_body["data"]["topic"] == "Testing"


def test_push_to_webhook_http_500():
    mock_resp = MagicMock()
    mock_resp.status_code = 500
    mock_resp.text = "Internal Server Error in n8n execution"

    with patch("requests.post", return_value=mock_resp):
        success, msg = push_to_webhook(
            "http://localhost:5678/webhook/test",
            "clips_extracted",
            {"clip_count": 2},
        )
        assert success is False
        assert "HTTP 500" in msg


def test_push_to_webhook_timeout():
    with patch("requests.post", side_effect=requests.exceptions.Timeout("Connection timed out")):
        success, msg = push_to_webhook(
            "http://localhost:5678/webhook/test",
            "storyboard_generated",
            {"topic": "Timeout test"},
            timeout=2.0,
        )
        assert success is False
        assert "timed out" in msg.lower()


def test_push_to_webhook_connection_error():
    with patch("requests.post", side_effect=requests.exceptions.ConnectionError("Connection refused")):
        success, msg = push_to_webhook(
            "http://localhost:5678/webhook/unreachable",
            "clips_extracted",
            {},
        )
        assert success is False
        assert "connection failed" in msg.lower()


def test_push_to_webhook_empty_url():
    success, msg = push_to_webhook("", "test", {})
    assert success is False
    assert "No webhook URL provided" in msg


