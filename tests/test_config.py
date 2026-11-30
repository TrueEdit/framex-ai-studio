"""Unit tests for framex.config module."""

from pathlib import Path
from framex.config import (
    HardwareProfile,
    detect_hardware,
    get_cache_dir,
    get_subcache_dir,
    get_system_diagnostics,
    get_webhook_url,
    get_workspace_root,
)


def test_get_workspace_root():
    root = get_workspace_root()
    assert isinstance(root, Path)
    assert root.exists()
    assert root.is_dir()


def test_cache_directories_creation():
    cache_dir = get_cache_dir()
    assert isinstance(cache_dir, Path)
    assert cache_dir.exists()
    assert cache_dir.is_dir()

    models_dir = get_subcache_dir("models")
    assert models_dir.exists()
    assert models_dir.parent == cache_dir

    exports_dir = get_subcache_dir("exports")
    assert exports_dir.exists()
    assert exports_dir.parent == cache_dir


def test_hardware_detection():
    hw = detect_hardware()
    assert isinstance(hw, HardwareProfile)
    assert hw.device in ("cpu", "cuda", "mps")
    assert isinstance(hw.device_name, str)
    assert hw.vram_total_mb >= 0.0
    assert hw.vram_free_mb >= 0.0
    assert hw.compute_type in ("int8", "float16", "int8_float16")
    assert isinstance(hw.low_vram_mode, bool)
    assert hw.cpu_cores >= 1


def test_system_diagnostics_structure():
    diag = get_system_diagnostics()
    assert isinstance(diag, dict)
    assert "version" in diag
    assert "hardware" in diag
    assert "cache" in diag
    assert "providers" in diag
    assert "libraries" in diag

    # Verify cache paths exist
    assert Path(diag["cache"]["root"]).exists()
    assert Path(diag["cache"]["models"]).exists()
    assert Path(diag["cache"]["exports"]).exists()
    assert "webhook_url" in diag["providers"]
    assert "depth_anything_v2_checkpoint" in diag["libraries"]


import os
from framex.engines.depth_keyer import find_local_depth_checkpoint


def test_depth_checkpoint_discovery(tmp_path: Path):
    # Empty dir -> None
    assert find_local_depth_checkpoint(tmp_path, "vits") is None
    assert find_local_depth_checkpoint(tmp_path, "vitb") is None

    # Create dummy vits checkpoint
    vits_file = tmp_path / "depth_anything_v2_vits.pth"
    vits_file.write_text("dummy vits weights")

    found_vits = find_local_depth_checkpoint(tmp_path, "vits")
    assert found_vits is not None
    assert found_vits.resolve() == vits_file.resolve()
    assert find_local_depth_checkpoint(tmp_path, "vitb") is None

    # Create dummy vitb checkpoint
    vitb_file = tmp_path / "depth_anything_v2_vitb.pth"
    vitb_file.write_text("dummy vitb weights")

    found_vitb = find_local_depth_checkpoint(tmp_path, "vitb")
    assert found_vitb is not None
    assert found_vitb.resolve() == vitb_file.resolve()


def test_get_webhook_url():
    # Test fallback / default
    assert get_webhook_url() is None or isinstance(get_webhook_url(), str)

    # Test explicit env var
    old_val = os.environ.get("FRAMEX_WEBHOOK_URL")
    try:
        os.environ["FRAMEX_WEBHOOK_URL"] = "http://127.0.0.1:5678/webhook/custom"
        assert get_webhook_url() == "http://127.0.0.1:5678/webhook/custom"
    finally:
        if old_val is not None:
            os.environ["FRAMEX_WEBHOOK_URL"] = old_val
        else:
            os.environ.pop("FRAMEX_WEBHOOK_URL", None)

