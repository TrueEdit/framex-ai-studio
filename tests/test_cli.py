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
    assert "Depth-Anything-V2" in result.output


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
    assert "Active Inference Backend" in result.output


def test_cli_greenscreen_batch_folder(tmp_path):
    runner = CliRunner()
    input_dir = tmp_path / "frames"
    output_dir = tmp_path / "out"
    input_dir.mkdir()
    for name in ("a.png", "b.JPG", "c.webp"):
        (input_dir / name).write_bytes(b"not-a-real-image")
    (input_dir / "notes.txt").write_text("ignored")

    result = runner.invoke(main, [
        "greenscreen",
        "--input-dir", str(input_dir),
        "--output-dir", str(output_dir),
        "--mode", "bokeh",
    ])

    assert result.exit_code == 0, result.output
    assert "Batch mode: 3 images" in result.output
    assert "Batch complete: 3/3 succeeded, 0 failed" in result.output
    assert "notes.txt" not in result.output


def test_cli_greenscreen_batch_rejects_single_file_flags(tmp_path):
    runner = CliRunner()
    input_dir = tmp_path / "frames"
    input_dir.mkdir()
    (input_dir / "a.png").write_bytes(b"not-a-real-image")

    result = runner.invoke(main, [
        "greenscreen",
        "--input-dir", str(input_dir),
        "--output-dir", str(tmp_path / "out"),
        "--input", "demo",
    ])

    assert result.exit_code == 2
    assert "replace --demo, --input and --output" in result.output


def test_cli_greenscreen_model_sizes(tmp_path):
    runner = CliRunner()
    out_vits = tmp_path / "vits.png"
    out_vitb = tmp_path / "vitb.png"

    # Test vits
    res_vits = runner.invoke(main, [
        "greenscreen",
        "--demo",
        "--model-size", "vits",
        "--output", str(out_vits),
    ])
    assert res_vits.exit_code == 0
    assert "vits" in res_vits.output.lower()
    assert "Active Inference Backend" in res_vits.output

    # Test vitb
    res_vitb = runner.invoke(main, [
        "greenscreen",
        "--demo",
        "--model-size", "vitb",
        "--output", str(out_vitb),
    ])
    assert res_vitb.exit_code == 0
    assert "vitb" in res_vitb.output.lower()


from framex.engines.depth_keyer import compute_depth_matte


def test_compute_depth_matte_fallback(tmp_path):
    # Test on demo/missing weights: falls back cleanly without error
    res = compute_depth_matte("demo", mode="bokeh", model_size="vits", output_path=str(tmp_path / "out.png"))
    assert res["success"] is True
    assert res["engine"] in ("simulated_fallback", "opencv_fallback")
    assert res["mode"] == "bokeh"
    assert res["model_size"] == "vits"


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


from unittest.mock import MagicMock, patch


def test_cli_script_demo_webhook():
    runner = CliRunner()
    mock_resp = MagicMock()
    mock_resp.status_code = 200

    with patch("requests.post", return_value=mock_resp):
        result = runner.invoke(main, [
            "script",
            "--demo",
            "--topic", "Automation Pipeline",
            "--webhook-url", "http://localhost:5678/webhook/test",
        ])
        assert result.exit_code == 0
        assert "Storyboard Pushed to Webhook Successfully" in result.output
        assert "storyboard_generated" in result.output


def test_cli_clip_demo_webhook():
    runner = CliRunner()
    mock_resp = MagicMock()
    mock_resp.status_code = 200

    with patch("requests.post", return_value=mock_resp):
        result = runner.invoke(main, [
            "clip",
            "--demo",
            "--webhook-url", "http://localhost:5678/webhook/test",
        ])
        assert result.exit_code == 0
        assert "Clips Pushed to Webhook Successfully" in result.output
        assert "clips_extracted" in result.output


def test_cli_webhook_unreachable_warning():
    runner = CliRunner()
    with patch("requests.post", side_effect=Exception("Connection refused")):
        result = runner.invoke(main, [
            "script",
            "--demo",
            "--webhook-url", "http://127.0.0.1:9999/unreachable",
        ])
        assert result.exit_code == 0
        assert "Webhook Delivery Unreachable / Failed" in result.output


