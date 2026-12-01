"""FrameX AI Studio - Rich Command-Line Interface.

Commands:
- framex doctor: Hardware diagnostics, VRAM analysis, cache verification, and provider checks.
- framex script: 4-beat storyboard generator and retention engine auditor.
- framex clip: Low-VRAM audio transcription and viral hook extractor.
- framex greenscreen: Virtual studio chroma keyer and progressive bokeh engine.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import click
from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.progress import BarColumn, Progress, TextColumn
from rich.table import Table
from rich.text import Text

from framex import __version__
from framex.config import get_system_diagnostics, get_webhook_url
from framex.engines.depth_keyer import (
    CV2_AVAILABLE,
    apply_chroma_key,
    apply_progressive_bokeh,
    compute_depth_matte,
    find_local_depth_checkpoint,
)
from framex.engines.podreels import (
    extract_viral_hooks,
    transcribe_audio_low_vram,
)
from framex.engines.scriptdoctor import (
    create_demo_storyboard,
)
from framex.exporters.studio_export import (
    export_srt,
    export_storyboard_csv,
    export_storyboard_pdf,
    export_storyboard_xlsx,
    export_vtt,
    push_to_webhook,
)

console = Console()

IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}


def collect_batch_images(input_dir: Path) -> list[Path]:
    """Return supported image files in ``input_dir``, sorted by name."""
    return sorted(
        path
        for path in input_dir.iterdir()
        if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES
    )


def print_banner() -> None:
    """Displays the FrameX AI Studio ASCII banner."""
    banner_text = Text(
        "╔═══════════════════════════════════════════════════════════════╗\n"
        f"║   FRAMEX AI STUDIO v{__version__} - Studio Automation & Low-VRAM Engine ║\n"
        "╚═══════════════════════════════════════════════════════════════╝",
        style="bold cyan",
    )
    console.print(banner_text)


@click.group()
@click.version_option(version=__version__, prog_name="framex")
def main() -> None:
    """FrameX AI Studio: Production-grade media & studio automation toolkit."""
    pass


@main.command(name="doctor")
def cmd_doctor() -> None:
    """Perform hardware, VRAM, cache, and provider health diagnostics."""
    print_banner()
    diag = get_system_diagnostics()

    # Hardware Table
    hw_table = Table(title="Hardware & Low-VRAM Environment", box=box.ROUNDED)
    hw_table.add_column("Parameter", style="cyan", no_wrap=True)
    hw_table.add_column("Detected Value", style="bold green")

    hw = diag["hardware"]
    hw_table.add_row("Execution Device", hw["device"].upper())
    hw_table.add_row("Device Name", str(hw["device_name"]))
    hw_table.add_row("Total VRAM", f"{hw['vram_total_mb']} MB")
    hw_table.add_row("Free VRAM", f"{hw['vram_free_mb']} MB")
    hw_table.add_row("Low-VRAM Guard", "ENABLED (Optimized for <= 4GB VRAM)" if hw["low_vram_mode"] else "Standard")
    hw_table.add_row("Compute Precision", hw["compute_type"])
    hw_table.add_row("CPU Physical Cores", str(hw["cpu_cores"]))
    hw_table.add_row("Optimal Whisper Profile", f"{hw['recommended_whisper_model']} (int8 quantized)")
    console.print(hw_table)

    # Cache Lockdown Table
    cache_table = Table(title="Workspace-Locked Cache Directories", box=box.ROUNDED)
    cache_table.add_column("Category", style="cyan")
    cache_table.add_column("Path", style="yellow")
    for key, path in diag["cache"].items():
        cache_table.add_row(key.capitalize(), path)
    console.print(cache_table)

    # Provider & Dependencies Table
    prov_table = Table(title="LLM Providers & Media Engines", box=box.ROUNDED)
    prov_table.add_column("Component", style="cyan")
    prov_table.add_column("Status", style="bold")
    prov_table.add_column("Notes", style="white")

    prov = diag["providers"]
    libs = diag["libraries"]

    prov_table.add_row("Ollama (Local LLM)", "ONLINE / CONFIGURED" if prov["ollama_url"] else "OFFLINE", prov["ollama_url"])
    prov_table.add_row("Groq Cloud", "READY" if prov["groq_ready"] else "NOT SET", "Ultra-fast inference (optional)")
    prov_table.add_row("Google Gemini", "READY" if prov["gemini_ready"] else "NOT SET", "Multimodal intelligence (optional)")
    prov_table.add_row("faster-whisper", "INSTALLED" if libs["faster_whisper"] else "LIGHTWEIGHT FALLBACK", "Local CTranslate2 audio transcription")
    prov_table.add_row("OpenCV (cv2)", "INSTALLED" if libs["opencv"] else "LIGHTWEIGHT FALLBACK", "Depth keying & bokeh rendering")
    prov_table.add_row("PyTorch", "INSTALLED" if libs["torch"] else "OFFLINE", "Tensor acceleration")

    depth_ckpt = libs.get("depth_anything_v2_checkpoint")
    if depth_ckpt:
        ckpt_filename = Path(depth_ckpt).name
        prov_table.add_row("Depth-Anything-V2", f"FOUND ({ckpt_filename})", str(depth_ckpt))
    else:
        prov_table.add_row("Depth-Anything-V2", "NOT FOUND (Optional)", "Place depth_anything_v2_vits.pth in .framex_cache/models/")
    console.print(prov_table)

    console.print("\n[bold green]✓ FrameX Studio OS check complete. Environment is operational![/bold green]\n")


@main.command(name="script")
@click.option("--demo", is_flag=True, default=False, help="Generate deterministic reference 4-beat storyboard.")
@click.option("--topic", default="Studio Automation for Creators", help="Topic for the storyboard.")
@click.option("--export-csv", default=None, help="Filepath to export UTF-8-SIG CSV.")
@click.option("--export-xlsx", default=None, help="Filepath to export styled Excel sheet.")
@click.option("--export-pdf", default=None, help="Filepath to export formatted PDF dossier.")
@click.option("--webhook-url", "webhook_url", envvar="FRAMEX_WEBHOOK_URL", default=None, help="Webhook URL to push storyboard payload (e.g. n8n).")
def cmd_script(
    demo: bool,
    topic: str,
    export_csv: Optional[str],
    export_xlsx: Optional[str],
    export_pdf: Optional[str],
    webhook_url: Optional[str],
) -> None:
    """Generate and audit retention-engineered 4-beat video storyboards."""
    print_banner()

    console.print(f"[bold yellow]Generating storyboard for:[/bold yellow] [bold white]{topic}[/bold white]...")
    storyboard = create_demo_storyboard(topic)

    # Render beats table
    table = Table(title=f"Storyboard: {storyboard.title}", box=box.ROUNDED)
    table.add_column("#", style="dim", width=3)
    table.add_column("Beat", style="bold cyan", width=10)
    table.add_column("Time", justify="right", width=6)
    table.add_column("Framing", style="magenta", width=18)
    table.add_column("Visual Direction", style="white", width=36)
    table.add_column("Audio / Dialogue", style="green", width=36)

    for idx, b in enumerate(storyboard.beats, start=1):
        table.add_row(
            str(idx),
            b.beat_type.value,
            f"{b.duration_s}s",
            b.shot_type,
            b.visual_direction,
            b.audio_dialogue,
        )
    console.print(table)

    # Render Audit Card
    if storyboard.audit:
        audit = storyboard.audit
        score_color = "green" if audit.passed else "red"
        audit_text = Text()
        audit_text.append(f"Overall Retention Score: {audit.overall_score} / 100\n", style=f"bold {score_color}")
        audit_text.append(f"Verdict: {audit.verdict}\n\n", style="bold white")
        audit_text.append(
            f"• Hook Punchiness: {audit.hook_score}/30\n"
            f"• Pacing Rhythm: {audit.pacing_score}/30\n"
            f"• Shot Variety: {audit.shot_variety_score}/20\n"
            f"• CTA Tightness: {audit.cta_score}/20\n\n",
            style="cyan",
        )
        if audit.strengths:
            audit_text.append("Strengths:\n", style="bold green")
            for s in audit.strengths:
                audit_text.append(f"  ✔ {s}\n", style="green")
        if audit.recommendations:
            audit_text.append("\nOptimization Recommendations:\n", style="bold yellow")
            for r in audit.recommendations:
                audit_text.append(f"  ⚠ {r}\n", style="yellow")

        panel = Panel(audit_text, title="Deterministic Retention Audit", border_style=score_color, box=box.ROUNDED)
        console.print(panel)

    # Process requested exports
    if export_csv:
        out = export_storyboard_csv(storyboard, export_csv)
        console.print(f"[bold green]✓ Exported CSV (UTF-8-SIG):[/bold green] {out}")
    if export_xlsx:
        out = export_storyboard_xlsx(storyboard, export_xlsx)
        console.print(f"[bold green]✓ Exported Styled Excel (XLSX):[/bold green] {out}")
    if export_pdf:
        out = export_storyboard_pdf(storyboard, export_pdf)
        console.print(f"[bold green]✓ Exported Formatted PDF:[/bold green] {out}")

    # Webhook delivery
    target_webhook = webhook_url or get_webhook_url()
    if target_webhook:
        scenes = [b.to_dict() for b in storyboard.beats]
        payload = {
            "topic": topic,
            "retention_score": storyboard.audit.overall_score if storyboard.audit else 0,
            "verdict": storyboard.audit.verdict if storyboard.audit else "N/A",
            "scene_count": len(storyboard.beats),
            "scenes": scenes,
        }
        success, msg = push_to_webhook(target_webhook, "storyboard_generated", payload)
        if success:
            panel = Panel(
                f"[bold green]✓ Storyboard Pushed to Webhook Successfully![/bold green]\n"
                f"[white]Endpoint:[/white] [cyan]{target_webhook}[/cyan]\n"
                f"[white]Status:[/white] [green]{msg}[/green]\n"
                f"[dim]Event: storyboard_generated ({len(scenes)} scenes)[/dim]",
                title="n8n / Notion Studio Pipeline",
                border_style="green",
                box=box.ROUNDED,
            )
            console.print(panel)
        else:
            panel = Panel(
                f"[bold yellow]⚠ Webhook Delivery Unreachable / Failed[/bold yellow]\n"
                f"[white]Endpoint:[/white] [cyan]{target_webhook}[/cyan]\n"
                f"[white]Status:[/white] [yellow]{msg}[/yellow]\n"
                f"[dim]Check that your n8n container is running (docker compose up -d)[/dim]",
                title="n8n / Notion Pipeline Notice",
                border_style="yellow",
                box=box.ROUNDED,
            )
            console.print(panel)


@main.command(name="clip")
@click.option("--demo", is_flag=True, default=False, help="Run on reference podcast audio in offline mode.")
@click.option("--audio", default="demo", help="Audio file path (or 'demo' for reference podcast).")
@click.option("--provider", default="auto", type=click.Choice(["auto", "ollama", "groq", "gemini"]), help="LLM provider.")
@click.option("--topic", default="", help="Focus topic for hook extraction.")
@click.option("--export-json", default=None, help="Export extracted clips to JSON file.")
@click.option("--export-srt", "export_srt_path", default=None, help="Export synchronized subtitles (.srt) for the top-scoring clip.")
@click.option("--export-vtt", "export_vtt_path", default=None, help="Export synchronized subtitles (.vtt) for the top-scoring clip.")
@click.option("--webhook-url", "webhook_url", envvar="FRAMEX_WEBHOOK_URL", default=None, help="Webhook URL to push clips payload (e.g. n8n).")
def cmd_clip(
    demo: bool,
    audio: str,
    provider: str,
    topic: str,
    export_json: Optional[str],
    export_srt_path: Optional[str],
    export_vtt_path: Optional[str],
    webhook_url: Optional[str],
) -> None:
    """Transcribe audio and extract viral podcast reels (handling Tunisian Derja & multilingual audio)."""
    print_banner()

    audio_source = "demo" if demo else audio
    console.print(f"[bold cyan]Transcribing audio source:[/bold cyan] {audio_source}")
    segments = transcribe_audio_low_vram(audio_source)
    console.print(f"[bold green]✓ Transcription complete:[/bold green] {len(segments)} segments processed.")

    console.print(f"[bold yellow]Extracting viral hook clips (provider: {provider})...[/bold yellow]")
    result = extract_viral_hooks(segments, provider=provider, topic=topic, audio_source=audio)

    # Render Clips
    table = Table(title=f"Extracted Viral Reels ({result.provider_used})", box=box.ROUNDED)
    table.add_column("Score", justify="center", style="bold green", width=7)
    table.add_column("Archetype", style="magenta", width=22)
    table.add_column("Timecode", style="cyan", width=18)
    table.add_column("Viral Hook & Headline", style="white", width=34)
    table.add_column("Derja / Dialect Nuance", style="yellow", width=26)

    for c in result.clips:
        table.add_row(
            f"{c.retention_score}/100",
            c.viral_archetype,
            f"{c.start_time} - {c.end_time}",
            f"[bold]{c.headline}[/bold]\n\"{c.hook_beat}\"",
            c.derja_nuance,
        )
    console.print(table)

    if export_json:
        p = Path(export_json)
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(result.to_dict(), f, indent=2, ensure_ascii=False)
        console.print(f"[bold green]✓ Exported JSON dossier to:[/bold green] {p.resolve()}")

    if (export_srt_path or export_vtt_path) and result.clips:
        top_clip = max(result.clips, key=lambda c: c.retention_score)
        segment_dicts = [s.to_dict() if hasattr(s, "to_dict") else s for s in result.segments]

        if export_srt_path:
            srt_path = export_srt(segment_dicts, top_clip.debut_sec, top_clip.fin_sec, export_srt_path)
            console.print(
                f"[bold green]✓ Exported Subtitles (SRT):[/bold green] {srt_path} "
                f"[dim](clip: {top_clip.start_time} - {top_clip.end_time}, score: {top_clip.retention_score})[/dim]"
            )

        if export_vtt_path:
            vtt_path = export_vtt(segment_dicts, top_clip.debut_sec, top_clip.fin_sec, export_vtt_path)
            console.print(
                f"[bold green]✓ Exported Subtitles (VTT):[/bold green] {vtt_path} "
                f"[dim](clip: {top_clip.start_time} - {top_clip.end_time}, score: {top_clip.retention_score})[/dim]"
            )

    # Webhook delivery
    target_webhook = webhook_url or get_webhook_url()
    if target_webhook:
        clips_payload = []
        for c in result.clips:
            clip_dict = c.to_dict()
            clip_dict["debut_sec"] = c.debut_sec
            clip_dict["fin_sec"] = c.fin_sec
            clip_dict["titre"] = c.headline
            clip_dict["archetype"] = c.viral_archetype
            clip_dict["score"] = c.retention_score
            clips_payload.append(clip_dict)

        payload = {
            "audio_source": audio_source,
            "provider": result.provider_used,
            "clip_count": len(result.clips),
            "clips": clips_payload,
        }
        success, msg = push_to_webhook(target_webhook, "clips_extracted", payload)
        if success:
            panel = Panel(
                f"[bold green]✓ Clips Pushed to Webhook Successfully![/bold green]\n"
                f"[white]Endpoint:[/white] [cyan]{target_webhook}[/cyan]\n"
                f"[white]Status:[/white] [green]{msg}[/green]\n"
                f"[dim]Event: clips_extracted ({len(clips_payload)} clips)[/dim]",
                title="n8n / Notion Studio Pipeline",
                border_style="green",
                box=box.ROUNDED,
            )
            console.print(panel)
        else:
            panel = Panel(
                f"[bold yellow]⚠ Webhook Delivery Unreachable / Failed[/bold yellow]\n"
                f"[white]Endpoint:[/white] [cyan]{target_webhook}[/cyan]\n"
                f"[white]Status:[/white] [yellow]{msg}[/yellow]\n"
                f"[dim]Check that your n8n container is running (docker compose up -d)[/dim]",
                title="n8n / Notion Pipeline Notice",
                border_style="yellow",
                box=box.ROUNDED,
            )
            console.print(panel)


@main.command(name="greenscreen")
@click.option("--demo", is_flag=True, default=False, help="Run on demo frame.")
@click.option("--input", "input_path", default=None, help="Input image path (default: demo).")
@click.option("--output", "output_path", default=None, help="Destination output path.")
@click.option("--input-dir", "input_dir", type=click.Path(exists=True, file_okay=False, path_type=Path), default=None, help="Process every supported image in this folder.")
@click.option("--output-dir", "output_dir", type=click.Path(file_okay=False, path_type=Path), default=None, help="Write batch outputs here, keeping each input filename.")
@click.option("--mode", default="bokeh", type=click.Choice(["chroma", "bokeh"]), help="Processing mode.")
@click.option("--bg", "bg_path", default=None, help="Optional custom background replacement image.")
@click.option("--model-size", default="vits", type=click.Choice(["vits", "vitb"], case_sensitive=False), help="Depth-Anything-V2 checkpoint size (vits or vitb).")
def cmd_greenscreen(
    demo: bool,
    input_path: Optional[str],
    output_path: Optional[str],
    input_dir: Optional[Path],
    output_dir: Optional[Path],
    mode: str,
    bg_path: Optional[str],
    model_size: str,
) -> None:
    """Chroma-key green-screen compositing and progressive bokeh background engine."""
    print_banner()

    if input_dir is not None:
        if demo or input_path is not None or output_path is not None or output_dir is None:
            raise click.UsageError("--input-dir and --output-dir replace --demo, --input and --output")
        if input_dir.resolve() == output_dir.resolve():
            raise click.UsageError("--output-dir must differ from --input-dir")
        files = collect_batch_images(input_dir)
        if not files:
            raise click.ClickException(f"No supported images found in {input_dir}")
        output_dir.mkdir(parents=True, exist_ok=True)

        console.print(f"[bold cyan]Batch mode:[/bold cyan] {len(files)} images from {input_dir}")
        failures: list[tuple[Path, str]] = []
        with Progress(
            TextColumn("[cyan]{task.description}"),
            BarColumn(),
            TextColumn("{task.completed}/{task.total}"),
            console=console,
        ) as progress:
            task = progress.add_task("Processing", total=len(files))
            for source in files:
                result = compute_depth_matte(
                    image_path=str(source),
                    mode=mode,
                    model_size=model_size,
                    output_path=str(output_dir / source.name),
                    replacement_bg_path=bg_path,
                )
                if not result.get("success"):
                    failures.append((source, str(result.get("diagnostics", {}).get("error", "unknown error"))))
                progress.advance(task)

        succeeded = len(files) - len(failures)
        console.print(
            f"[bold green]Batch complete:[/bold green] {succeeded}/{len(files)} succeeded, "
            f"{len(failures)} failed"
        )
        for source, error in failures:
            console.print(f"[red]✗ {source.name}:[/red] {error}")
        if failures:
            raise click.exceptions.Exit(1)
        return

    if output_dir is not None:
        raise click.UsageError("--output-dir requires --input-dir")

    actual_input = "demo" if demo or input_path is None else input_path
    actual_output = output_path or "exports/virtual_studio.png"

    console.print(f"[bold cyan]Processing mode:[/bold cyan] {mode.upper()}")
    console.print(f"[bold cyan]Model size requested:[/bold cyan] {model_size.lower()}")
    res = compute_depth_matte(
        image_path=actual_input,
        mode=mode,
        model_size=model_size,
        output_path=actual_output,
        replacement_bg_path=bg_path,
    )

    engine_name = res.get("engine", "simulated_fallback")
    backend_labels = {
        "depth_anything_v2_local": "[bold green]Depth-Anything-V2 Local (.pth)[/bold green]",
        "opencv_fallback": "[bold yellow]OpenCV Fallback (HSV / Gaussian blur)[/bold yellow]",
        "simulated_fallback": "[bold magenta]Simulated Pass (Lightweight fallback)[/bold magenta]",
    }
    backend_display = backend_labels.get(engine_name, engine_name)

    panel = Panel(
        f"[white]Active Inference Backend:[/white] {backend_display}\n"
        f"[white]Processing Mode:[/white] [cyan]{mode.upper()}[/cyan]\n"
        f"[white]Model Size Profile:[/white] [cyan]{model_size.lower()}[/cyan]\n"
        f"[white]Output Destination:[/white] [green]{res.get('output_path', actual_output)}[/green]\n"
        f"[dim]Diagnostics: {res.get('diagnostics', {})}[/dim]",
        title="Virtual Studio & Depth Keyer",
        border_style="green" if res.get("success") else "red",
        box=box.ROUNDED,
    )
    console.print(panel)

    if res.get("success"):
        console.print(f"[bold green]✓ Operation successful![/bold green] Output: {res.get('output_path', actual_output)}")
    else:
        console.print(f"[bold red]✗ Processing failed:[/bold red] {res.get('diagnostics', {}).get('error')}")


if __name__ == "__main__":
    main()
