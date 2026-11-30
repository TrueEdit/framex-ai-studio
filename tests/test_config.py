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


import os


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

