"""Unit tests for framex.cli module."""

from click.testing import CliRunner
from framex.cli import main


def test_cli_version():
    runner = CliRunner()
    result = runner.invoke(main, ["--version"])
    assert result.exit_code == 0
    assert "0.1.0" in result.output


def test_cli_doctor():
    runner = CliRunner()
    result = runner.invoke(main, ["doctor"])
    assert result.exit_code == 0
    assert "Hardware & Low-VRAM Environment" in result.output
    assert "Workspace-Locked Cache Directories" in result.output


def test_cli_script_demo(tmp_path):
    runner = CliRunner()
    csv_file = str(tmp_path / "test.csv")
    pdf_file = str(tmp_path / "test.pdf")
    xlsx_file = str(tmp_path / "test.xlsx")

    result = runner.invoke(main, [
        "script",
        "--demo",
        "--topic", "Short Video Mastery",
        "--export-csv", csv_file,
        "--export-pdf", pdf_file,
        "--export-xlsx", xlsx_file,
    ])
    assert result.exit_code == 0
    assert "Overall Retention Score" in result.output


def test_cli_clip_demo(tmp_path):
    runner = CliRunner()
    json_file = str(tmp_path / "clips.json")

    result = runner.invoke(main, [
        "clip",
        "--demo",
        "--export-json", json_file,
    ])
    assert result.exit_code == 0
    assert "Extracted Viral Reels" in result.output


def test_cli_greenscreen():
    runner = CliRunner()
    result = runner.invoke(main, [
        "greenscreen",
        "--mode", "bokeh",
        "--input", "demo",
        "--output", "test_bokeh.png",
    ])
    assert result.exit_code == 0
    assert "Operation successful" in result.output


def test_cli_clip_demo_subtitles(tmp_path):
    runner = CliRunner()
    srt_file = tmp_path / "clip.srt"
    vtt_file = tmp_path / "clip.vtt"

    result = runner.invoke(main, [
        "clip",
        "--demo",
        "--export-srt", str(srt_file),
        "--export-vtt", str(vtt_file),
    ])
    assert result.exit_code == 0
    assert "Exported Subtitles (SRT)" in result.output
    assert "Exported Subtitles (VTT)" in result.output
    assert srt_file.exists() and srt_file.stat().st_size > 0
    assert vtt_file.exists() and vtt_file.stat().st_size > 0

