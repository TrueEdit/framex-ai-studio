# FrameX AI Studio (`framex-ai-studio`)

[![CI](https://github.com/belhssan-jedday/framex-ai-studio/actions/workflows/ci.yml/badge.svg)](https://github.com/belhssan-jedday/framex-ai-studio/actions)
[![Python 3.10 | 3.11](https://img.shields.io/badge/python-3.10%20%7C%203.11-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![VRAM Optimized](https://img.shields.io/badge/VRAM-4GB%20Optimized-green.svg)](#low-vram-architecture)

> **Production-grade, open-source Python CLI and Media Studio Automation framework engineered for consumer GPUs (<= 4GB VRAM) and local-first workflows.**

---

## 🚀 Overview & Core Vision

**FrameX AI Studio** bridges the gap between resource-constrained creative studios and modern generative AI automation. Designed from day one to operate efficiently on affordable consumer hardware (e.g. 4GB VRAM laptops or desktop cards) and fully offline when needed, FrameX unifies four real-world production engines into a modular, installable toolkit.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                             FRAMEX AI STUDIO                                │
└──────┬────────────────────┬───────────────────────┬───────────────────┬─────┘
       │                    │                       │                   │
       ▼                    ▼                       ▼                   ▼
┌──────────────┐     ┌──────────────┐       ┌──────────────┐    ┌──────────────┐
│   PodReels   │     │ ScriptDoctor │       │  DepthKeyer  │    │  Studio OS   │
│ Audio Engine │     │ Retention AI │       │ Virtual Cam  │    │ Infrastructure│
├──────────────┤     ├──────────────┤       ├──────────────┤    ├──────────────┤
│• Low-VRAM    │     │• 4-Beat Hook │       │• Chroma Key  │    │• n8n Engine  │
│  Whisper int8│     │  Tension/CTA │       │  Refinement  │    │• PostgreSQL  │
│• Multi-LLM   │     │• Deterministic│      │• Progressive │    │• Redis Queue │
│  Ollama/Groq │     │  Audit Score │       │  Bokeh Blur  │    │• MinIO S3    │
│• Derja/Arabic│     │• PDF/XLSX/CSV│       │• CPU Fallback│    │• CRM Schema  │
└──────────────┘     └──────────────┘       └──────────────┘    └──────────────┘
```

---

## ⚡ The Four Studio Automation Engines

### 1. `framex.engines.podreels` (Audio & Viral Clip Discovery)
- **Low-VRAM Audio Transcription**: Wraps `faster-whisper` using `int8` quantization and CPU fallback to transcribe hour-long podcasts in low memory without CUDA out-of-memory errors.
- **Strict Local Cache Lockdown**: Automatically restricts model weights and temporary audio splits to `.framex_cache/` inside the active workspace.
- **Multilingual & Tunisian Derja Support**: Built-in prompts recognize dialect markers (e.g. *chnowa*, *kifech*, *barcha*, *10 mleyen*) and technical loanwords.
- **Multi-Provider LLM Integration**: Pluggable backend routing across Local Ollama, Groq Cloud, Google Gemini, or offline deterministic mode.

### 2. `framex.engines.scriptdoctor` (Retention Engineering & Storyboarding)
- **The 4-Beat Architecture**: Enforces the high-retention video formula:
  $$\text{Hook (0-4s)} \longrightarrow \text{Tension (4-12s)} \longrightarrow \text{Value (12-40s)} \longrightarrow \text{CTA (40-45s)}$$
- **Deterministic 0-100 Retention Score**: Algorithmic scoring evaluating hook brevity, pacing rhythm, framing diversity, and call-to-action tightness.
- **Multi-Format Studio Exporters**:
  - `UTF-8-SIG CSV` for Excel, Google Sheets, and CRM ingestion.
  - `Styled XLSX` with brand palettes, beat indicators, and retention metric cards.
  - `Formatted PDF` dossier ready for creative review and client presentation.

### 3. `framex.engines.depth_keyer` (Virtual Studio & Progressive Bokeh)
- **Chroma Keying**: HSV color thresholding, morphological closing, and Gaussian edge feathering.
- **Progressive Bokeh**: Simulates cinema lens shallow depth-of-field while preserving subject sharpness.
- **Graceful Fallback**: Automatically degrades to simulated mode if OpenCV is not installed.

### 4. `infrastructure/` (Self-Hosted Studio OS)
- **Docker Compose Stack**: Preconfigured `n8n` automation server, `PostgreSQL 16` database, `Redis 7` task queue, and `MinIO` S3-compatible media storage.
- **Relational CRM Schema (`schema.sql`)**: Production tables for companies, contacts, sales opportunities, studio service catalog, and project deliverables.

---

## 📦 Installation

### Option A: Lightweight Core (Recommended for CI & Fast Setup)
Installs the CLI, ScriptDoctor retention engine, report generators, and diagnostic tools in seconds without heavy C++ or PyTorch dependencies:

```bash
# Clone the repository
git clone https://github.com/belhssan-jedday/framex-ai-studio.git
cd framex-ai-studio

# Create virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1   # Windows PowerShell
# or: source venv/bin/activate # Linux / macOS

# Install core package
pip install -r requirements.txt
pip install -e .
```

### Option B: Full ML & Computer Vision Acceleration
To enable local Whisper GPU transcription, OpenCV live background keying, and cloud LLM SDKs:

```bash
pip install -r requirements-ml.txt
```

---

## 🛠️ CLI Quickstart Guide

### 1. Hardware & Environment Diagnostics
Check detected GPU capabilities, available VRAM, cache lock, and provider readiness:
```bash
framex doctor
```

### 2. Generate and Audit a Video Storyboard
Generate a 4-beat retention storyboard and export formatted dossiers in one command, optionally pushing directly to an n8n webhook:
```bash
framex script --demo --topic "Shorts Automation Formula" \
  --export-csv exports/storyboard.csv \
  --export-xlsx exports/storyboard.xlsx \
  --export-pdf exports/storyboard.pdf \
  --webhook-url http://localhost:5678/webhook/framex-studio-ingest
```

### 3. Extract Viral Podcast Reels
Extract viral hooks from an audio podcast (works offline or connects to Ollama/Groq/Gemini), with synchronized subtitle generation and n8n webhook dispatch:
```bash
# Offline reference demo with JSON dossier, subtitles, and webhook dispatch:
framex clip --demo \
  --export-json exports/clips.json \
  --export-srt exports/clip_01.srt \
  --export-vtt exports/clip_01.vtt \
  --webhook-url http://localhost:5678/webhook/framex-studio-ingest

# Using custom audio with Groq:
framex clip --audio podcast_ep12.mp3 --provider groq --topic "Startup Growth"
```

### 4. Virtual Green-Screen & Bokeh Compositing (Depth-Anything-V2)
Run background keying or progressive depth-of-field bokeh enhancement using local Depth-Anything-V2 checkpoints or graceful OpenCV fallbacks:
```bash
# Offline demo with Depth-Anything-V2 vits profile:
framex greenscreen --mode bokeh --demo --model-size vits --output exports/studio_matte.png

# Custom camera frame with custom studio backdrop:
framex greenscreen --mode chroma --input footage/frame_001.png --bg assets/studio_bg.png --model-size vitb
```
> **Low-VRAM Note**: Place `depth_anything_v2_vits.pth` or `depth_anything_v2_vitb.pth` inside `.framex_cache/models/` for local neural depth estimation. Memory is automatically cleaned up (`torch.cuda.empty_cache()`) to guarantee execution under 4 GB VRAM.

---

## 🐳 Self-Hosted Studio OS Deployment

Launch the complete self-hosted CRM, media bucket, and automation workflow stack:

```bash
cd infrastructure
docker compose up -d
```

| Service | Access URL | Default Credentials | Purpose |
| :--- | :--- | :--- | :--- |
| **n8n Automation** | `http://localhost:5678` | No auth (local) | Workflow triggers & webhook automations |
| **MinIO Console** | `http://localhost:9001` | `framex_minio_admin` / `framex_minio_secret` | Media assets & render storage |
| **MinIO S3 API** | `http://localhost:9000` | (S3 Access Keys) | Raw footage and proxy uploads |
| **PostgreSQL** | `localhost:5432` | `framex_admin` / `framex_secret_pass` | Relational CRM & project deliverables |
| **Redis** | `localhost:6379` | None | Background task queue broker |

### Automated n8n to Notion Pipeline Template
FrameX provides a pre-configured, importable n8n workflow at [`infrastructure/workflows/framex_studio_notion_webhook.json`](infrastructure/workflows/framex_studio_notion_webhook.json):
- **Webhook Endpoint**: Listens on `POST /webhook/framex-studio-ingest` for standardized envelopes.
- **Event Router**: Dispatches `storyboard_generated` and `clips_extracted` payloads through dedicated branches.
- **Item Splitter & Notion Sync**: Splits scenes and viral clips into individual records and creates pages in Notion with title, timecodes, retention scores, and dialect notes.
- **Environment Automation**: Set `FRAMEX_WEBHOOK_URL` in `.env` to automatically dispatch every CLI run without passing `--webhook-url`.

---

## 🧪 Running Unit Tests

Unit tests run completely offline and verify hardware detection, storyboard retention scoring algorithms, and multi-format exporters:

```bash
pytest -v
```

---

## 🗺️ Roadmap

### `v0.1.0` — Foundation & Local-First CLI (Released)
- [x] Hardware & Low-VRAM diagnostics (`framex doctor`) with strict `.framex_cache/` workspace isolation
- [x] Podcast transcription & multi-provider viral hook extraction (`framex clip`)
- [x] 4-beat retention storyboard generator & deterministic `0–100` audit engine (`framex script`)
- [x] Editorial exporters (`UTF-8-SIG` CSV, styled `.xlsx`, ReportLab `.pdf`)
- [x] Self-hosted Studio OS (`docker-compose.yml` + PostgreSQL relational schema)

### `v0.2.0` — Subtitle Sync & Ecosystem Connectors (In Progress)
- [x] Synchronized `.srt` and `.vtt` subtitle generation for extracted clips (#1)
- [x] Local `Depth-Anything-V2` checkpoint inference under 4 GB VRAM (#2)
- [x] Direct `--webhook-url` integration for n8n & Notion Studio OS pipelines (#3)
- [ ] Batch folder processing for `framex greenscreen`

## 📄 License

Distributed under the [MIT License](LICENSE). Copyright &copy; 2026 Belhssan Jedday / FrameX Production.
