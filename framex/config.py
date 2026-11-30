"""FrameX AI Studio - Configuration & Hardware Diagnostics Module.

Handles low-VRAM detection, device allocation (CUDA/MPS/CPU),
quantization strategies, and workspace-locked cache directory paths.
"""

from __future__ import annotations

import os
import platform
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional
from dotenv import load_dotenv

# Load environment variables from .env file in current workspace
load_dotenv()


@dataclass
class HardwareProfile:
    """Represents detected hardware capabilities and execution recommendations."""
    device: str
    device_name: str
    vram_total_mb: float
    vram_free_mb: float
    compute_type: str
    low_vram_mode: bool
    recommended_whisper_model: str
    cpu_cores: int
    platform_info: str


def get_workspace_root() -> Path:
    """Returns the absolute path to the root workspace directory."""
    return Path(os.getcwd()).resolve()


def get_cache_dir() -> Path:
    """Returns the workspace-locked cache directory.

    Respects FRAMEX_CACHE_DIR env var or defaults to .framex_cache within workspace.
    Guarantees the directory exists.
    """
    custom_dir = os.getenv("FRAMEX_CACHE_DIR")
    if custom_dir:
        cache_path = Path(custom_dir)
        if not cache_path.is_absolute():
            cache_path = get_workspace_root() / cache_path
    else:
        cache_path = get_workspace_root() / ".framex_cache"

    cache_path.mkdir(parents=True, exist_ok=True)
    return cache_path.resolve()


def get_subcache_dir(category: str) -> Path:
    """Returns a designated sub-directory in the local cache (e.g., models, temp_audio, exports)."""
    sub_dir = get_cache_dir() / category
    sub_dir.mkdir(parents=True, exist_ok=True)
    return sub_dir.resolve()


def detect_hardware() -> HardwareProfile:
    """Performs deep hardware diagnostics.

    Inspects CUDA, Apple Silicon MPS, or CPU availability, calculates free VRAM,
    and determines optimal compute types for constrained consumer GPUs (e.g., 4GB VRAM).
    """
    cpu_count = os.cpu_count() or 1
    os_info = f"{platform.system()} {platform.release()} ({platform.machine()})"

    # Default baseline: CPU fallback
    device = "cpu"
    device_name = platform.processor() or "Generic CPU"
    vram_total = 0.0
    vram_free = 0.0
    compute_type = "int8"
    low_vram = True
    recommended_model = "base"

    # Attempt PyTorch CUDA inspection if torch is installed
    try:
        import torch

        if torch.cuda.is_available():
            device = "cuda"
            device_name = torch.cuda.get_device_name(0)
            props = torch.cuda.get_device_properties(0)
            vram_total = props.total_memory / (1024 * 1024)  # MB

            # Query free memory
            try:
                free_mem, _ = torch.cuda.mem_get_info(0)
                vram_free = free_mem / (1024 * 1024)
            except Exception:
                vram_free = vram_total

            # Optimize for low-VRAM GPUs (e.g. 4GB VRAM)
            if vram_total <= 4500:  # ~4GB VRAM card
                low_vram = True
                compute_type = "int8_float16" if torch.cuda.is_bf16_supported() else "int8"
                recommended_model = "small" if vram_free > 2000 else "base"
            elif vram_total <= 8500:  # ~8GB VRAM card
                low_vram = False
                compute_type = "float16"
                recommended_model = "medium"
            else:  # High-end GPU
                low_vram = False
                compute_type = "float16"
                recommended_model = "large-v3"
        elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            device = "mps"
            device_name = "Apple Silicon GPU (MPS)"
            vram_total = 8192.0  # Shared memory approximation
            vram_free = 4096.0
            compute_type = "float16"
            low_vram = False
            recommended_model = "small"
    except ImportError:
        # PyTorch not installed; remain on pure CPU mode
        pass

    return HardwareProfile(
        device=device,
        device_name=device_name,
        vram_total_mb=round(vram_total, 2),
        vram_free_mb=round(vram_free, 2),
        compute_type=compute_type,
        low_vram_mode=low_vram,
        recommended_whisper_model=recommended_model,
        cpu_cores=cpu_count,
        platform_info=os_info,
    )


def get_webhook_url() -> Optional[str]:
    """Returns the configured webhook endpoint URL, if any."""
    url = os.getenv("FRAMEX_WEBHOOK_URL", "").strip()
    return url or None


def get_system_diagnostics() -> Dict[str, Any]:
    """Compiles a complete diagnostic dictionary of the local studio environment."""
    hw = detect_hardware()
    cache_root = get_cache_dir()

    ollama_url = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
    groq_configured = bool(os.getenv("GROQ_API_KEY"))
    gemini_configured = bool(os.getenv("GEMINI_API_KEY"))
    webhook_url = get_webhook_url()

    # Test optional dependency flags
    has_faster_whisper = False
    try:
        import faster_whisper  # noqa: F401
        has_faster_whisper = True
    except ImportError:
        pass

    has_opencv = False
    try:
        import cv2  # noqa: F401
        has_opencv = True
    except ImportError:
        pass

    has_torch = False
    try:
        import torch  # noqa: F401
        has_torch = True
    except ImportError:
        pass

    depth_checkpoint = None
    try:
        from framex.engines.depth_keyer import find_local_depth_checkpoint
        ckpt_path = find_local_depth_checkpoint(get_subcache_dir("models"))
        if ckpt_path:
            depth_checkpoint = str(ckpt_path)
    except Exception:
        pass

    return {
        "version": "0.1.0",
        "python_version": sys.version.split()[0],
        "platform": hw.platform_info,
        "hardware": {
            "device": hw.device,
            "device_name": hw.device_name,
            "vram_total_mb": hw.vram_total_mb,
            "vram_free_mb": hw.vram_free_mb,
            "low_vram_mode": hw.low_vram_mode,
            "compute_type": hw.compute_type,
            "cpu_cores": hw.cpu_cores,
            "recommended_whisper_model": hw.recommended_whisper_model,
        },
        "cache": {
            "root": str(cache_root),
            "models": str(get_subcache_dir("models")),
            "temp_audio": str(get_subcache_dir("temp_audio")),
            "exports": str(get_subcache_dir("exports")),
        },
        "providers": {
            "ollama_url": ollama_url,
            "groq_ready": groq_configured,
            "gemini_ready": gemini_configured,
            "webhook_url": webhook_url,
        },
        "libraries": {
            "torch": has_torch,
            "faster_whisper": has_faster_whisper,
            "opencv": has_opencv,
            "depth_anything_v2_checkpoint": depth_checkpoint,
        },
    }
