# Contributing to FrameX AI Studio

Thank you for your interest in contributing to FrameX AI Studio! This project empowers media creators, video editors, and automation engineers with low-VRAM, production-grade tools.

---

## 🛠️ Development Setup

1. **Clone & Fork the Repository**
   ```bash
   git clone https://github.com/belhssan-jedday/framex-ai-studio.git
   cd framex-ai-studio
   ```

2. **Create a Dedicated Virtual Environment**
   ```bash
   python -m venv venv
   # On Windows:
   .\venv\Scripts\Activate.ps1
   # On Linux/macOS:
   source venv/bin/activate
   ```

3. **Install Dependencies in Editable Mode**
   ```bash
   # Core lightweight dependencies (tests run in <30 seconds)
   pip install -r requirements.txt
   pip install -e .

   # Optional ML / Computer Vision dependencies
   pip install -r requirements-ml.txt
   ```

4. **Run Unit Tests**
   ```bash
   pytest -v
   ```

---

## 📐 Coding Standards & Guidelines

- **Python Version**: Python 3.10+ required.
- **Typing**: Use static type annotations (`from __future__ import annotations`, `typing.Optional`, `typing.List`, etc.) on all public methods.
- **Docstrings**: Provide Google-style docstrings explaining purpose, arguments, and return types.
- **Zero-Dependency Core**: The core CLI (`framex doctor`, `framex script --demo`, `framex clip --demo`) MUST remain runnable without requiring GPU hardware, external cloud accounts, or heavy ML dependencies.
- **Deterministic Fallbacks**: Any engine interacting with external APIs (Ollama, Groq, Gemini) or optional libraries (faster-whisper, OpenCV) must include robust offline fallbacks.

---

## 🗺️ Good First Issues & Roadmap

Looking to make your first pull request? Here are high-impact areas:

- [ ] **FFmpeg Subtitle Burner**: Add ASS/SRT caption rendering with animated word-level highlights to `framex.engines.podreels`.
- [ ] **YOLOv8 Subject Tracker**: Add an automated bounding-box tracker for 9:16 vertical crop re-framing from 16:9 widescreen video.
- [ ] **Ollama Model Switcher**: Add dynamic local model discovery via `GET /api/tags` in `framex doctor`.
- [ ] **Web UI Previewer**: Build a lightweight FastAPI / Streamlit visual studio dashboard for shot lists.
- [ ] **Direct n8n Webhook Trigger**: Add a `framex publish` command that sends rendered reels directly to n8n webhooks.

---

## 🤝 Submitting a Pull Request

1. Create a feature branch: `git checkout -b feature/my-new-feature`
2. Commit with conventional commit messages: `git commit -m "feat(podreels): add word-level timestamp alignment"`
3. Verify test coverage: `pytest -v`
4. Push to your branch and open a Pull Request against `main`.
