"""FrameX ScriptDoctor Engine.

Retention-engineered video storyboard & shot-list generator and validator.
Enforces the 4-beat structure (Hook -> Tension -> Value -> CTA) with a
deterministic retention audit score (0-100), shot variety metrics, and pacing analysis.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class BeatType(str, Enum):
    """The four essential retention beats for high-performing video content."""
    HOOK = "HOOK"
    TENSION = "TENSION"
    VALUE = "VALUE"
    CTA = "CTA"


@dataclass
class ScriptBeat:
    """Represents a discrete shot or beat in the storyboard."""
    beat_type: BeatType
    title: str
    duration_s: float
    visual_direction: str
    audio_dialogue: str
    shot_type: str = "Medium Shot"
    sound_fx: str = ""
    b_roll_tags: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data["beat_type"] = self.beat_type.value
        return data


@dataclass
class RetentionAuditResult:
    """Comprehensive retention diagnostic evaluation."""
    overall_score: int
    hook_score: int
    pacing_score: int
    shot_variety_score: int
    cta_score: int
    passed: bool
    verdict: str
    recommendations: List[str]
    strengths: List[str]
    metrics: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class Storyboard:
    """Represents a complete video production storyboard and shot-list."""
    title: str
    target_platform: str
    beats: List[ScriptBeat]
    total_duration_s: float
    audit: Optional[RetentionAuditResult] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "target_platform": self.target_platform,
            "total_duration_s": self.total_duration_s,
            "beats": [b.to_dict() for b in self.beats],
            "audit": self.audit.to_dict() if self.audit else None,
        }


def audit_storyboard_retention(beats: List[ScriptBeat]) -> RetentionAuditResult:
    """Performs deterministic algorithmic retention analysis of a storyboard.

    Evaluates:
    - Hook punchiness (0-30 pts): target 2.5 - 5.0 seconds, concise opening dialogue.
    - Visual pacing (0-30 pts): optimal average shot length (2.0 - 4.5s), shot transitions.
    - Shot variety (0-20 pts): diverse framing (ECU, Medium, Screen, B-Roll).
    - CTA tightness (0-20 pts): concise single ask under 5.0s.
    """
    recommendations: List[str] = []
    strengths: List[str] = []

    if not beats:
        return RetentionAuditResult(
            overall_score=0,
            hook_score=0,
            pacing_score=0,
            shot_variety_score=0,
            cta_score=0,
            passed=False,
            verdict="FAILED - Empty storyboard",
            recommendations=["Storyboard contains no beats."],
            strengths=[],
            metrics={},
        )

    total_duration = sum(b.duration_s for b in beats)
    beat_types = [b.beat_type for b in beats]
    shot_types = [b.shot_type.strip().lower() for b in beats]

    # --- 1. Hook Score (0-30) ---
    hook_beats = [b for b in beats if b.beat_type == BeatType.HOOK]
    hook_score = 30
    hook_duration = sum(b.duration_s for b in hook_beats)

    if not hook_beats:
        hook_score = 0
        recommendations.append("Missing HOOK beat: Videos without a clear opening hook suffer 70%+ drop-off in 3 seconds.")
    else:
        if hook_duration > 6.0:
            penalty = min(20, int((hook_duration - 6.0) * 5))
            hook_score -= penalty
            recommendations.append(f"Hook is too long ({hook_duration:.1f}s). Trim opening to under 4.5s for peak retention.")
        elif hook_duration < 1.5:
            hook_score -= 10
            recommendations.append(f"Hook is too brief ({hook_duration:.1f}s) to communicate clear value or stakes.")
        else:
            strengths.append(f"Optimal hook length ({hook_duration:.1f}s) grabs attention within the crucial 3-second window.")

        # Check dialogue punchiness
        hook_dialogue = " ".join(b.audio_dialogue for b in hook_beats).split()
        if len(hook_dialogue) > 22:
            hook_score -= 8
            recommendations.append(f"Hook dialogue has {len(hook_dialogue)} words; condense to fewer than 18 words.")
        elif 5 <= len(hook_dialogue) <= 18:
            strengths.append("Hook dialogue is punchy and direct.")

    # --- 2. Pacing & Average Shot Length (0-30) ---
    pacing_score = 30
    avg_shot_duration = total_duration / len(beats) if beats else 0.0

    if avg_shot_duration > 5.5:
        pacing_score -= 18
        recommendations.append(f"Average shot length ({avg_shot_duration:.1f}s) is sluggish. Aim for 2.5s - 4.2s per visual change.")
    elif avg_shot_duration > 4.2:
        pacing_score -= 8
        recommendations.append(f"Average shot length ({avg_shot_duration:.1f}s) could be tighter for dynamic short video.")
    elif avg_shot_duration < 1.5:
        pacing_score -= 10
        recommendations.append("Pacing is overly frenetic (<1.5s/shot), risking cognitive overload.")
    else:
        strengths.append(f"Dynamic visual rhythm (avg {avg_shot_duration:.1f}s per shot).")

    # Check for 4-beat structure progression
    has_tension = any(b.beat_type == BeatType.TENSION for b in beats)
    has_value = any(b.beat_type == BeatType.VALUE for b in beats)
    if not has_tension:
        pacing_score -= 8
        recommendations.append("Missing TENSION beat: Content lacks emotional or technical stakes before presenting solutions.")
    if not has_value:
        pacing_score -= 12
        recommendations.append("Missing VALUE beat: Viewer leaves without actionable takeaway.")

    # --- 3. Shot Variety (0-20) ---
    shot_variety_score = 20
    unique_shots = set(shot_types)

    if len(unique_shots) == 1:
        shot_variety_score -= 15
        recommendations.append("Monotonous framing: Only 1 camera angle detected. Mix Close-ups, Medium shots, and B-Roll.")
    elif len(unique_shots) == 2:
        shot_variety_score -= 6
        recommendations.append("Limited framing: Expand from 2 shot types to 3+ for better visual stimulation.")
    else:
        strengths.append(f"Rich visual diversity ({len(unique_shots)} distinct shot perspectives).")

    # Check consecutive duplicate shots
    consecutive_dupes = sum(1 for i in range(len(shot_types) - 1) if shot_types[i] == shot_types[i + 1])
    if consecutive_dupes >= 2:
        shot_variety_score -= 4
        recommendations.append(f"Detected {consecutive_dupes} consecutive shots with identical framing. Alternate angles.")

    # --- 4. CTA Tightness (0-20) ---
    cta_score = 20
    cta_beats = [b for b in beats if b.beat_type == BeatType.CTA]
    cta_duration = sum(b.duration_s for b in cta_beats)

    if not cta_beats:
        cta_score = 10
        recommendations.append("No CTA beat detected: Add a crisp 3-4s concluding action step.")
    elif cta_duration > 6.0:
        penalty = min(15, int((cta_duration - 6.0) * 4))
        cta_score -= penalty
        recommendations.append(f"CTA is too long ({cta_duration:.1f}s). Keep final call-to-action under 5.0s to avoid drop-off.")
    else:
        strengths.append(f"Tight CTA ({cta_duration:.1f}s) preserves viewer goodwill and retention till the final frame.")

    # Clamp scores
    hook_score = max(0, min(30, hook_score))
    pacing_score = max(0, min(30, pacing_score))
    shot_variety_score = max(0, min(20, shot_variety_score))
    cta_score = max(0, min(20, cta_score))

    overall = hook_score + pacing_score + shot_variety_score + cta_score
    passed = overall >= 75

    if overall >= 90:
        verdict = "EXCELLENT - Elite retention architecture ready for production."
    elif overall >= 75:
        verdict = "GOOD - Strong pacing with minor polish opportunities."
    elif overall >= 55:
        verdict = "AVERAGE - Requires pacing refinement and hook sharpening."
    else:
        verdict = "REJECTED - High drop-off risk. Restructure beats before shooting."

    metrics = {
        "total_duration_s": round(total_duration, 1),
        "hook_duration_s": round(hook_duration, 1),
        "cta_duration_s": round(cta_duration, 1),
        "total_shots": len(beats),
        "average_shot_duration_s": round(avg_shot_duration, 2),
        "unique_framing_count": len(unique_shots),
        "beat_distribution": {b.value: sum(1 for x in beats if x.beat_type == b) for b in BeatType},
    }

    return RetentionAuditResult(
        overall_score=overall,
        hook_score=hook_score,
        pacing_score=pacing_score,
        shot_variety_score=shot_variety_score,
        cta_score=cta_score,
        passed=passed,
        verdict=verdict,
        recommendations=recommendations,
        strengths=strengths,
        metrics=metrics,
    )


def create_demo_storyboard(topic: str = "Studio Automation for Content Creators") -> Storyboard:
    """Generates a reference 4-beat retention-engineered video storyboard."""
    beats: List[ScriptBeat] = [
        ScriptBeat(
            beat_type=BeatType.HOOK,
            title="Pattern Interrupt / The Costly Mistake",
            duration_s=3.5,
            visual_direction="Fast zoom-in on stressed editor staring at 40GB rendering timeline. Red lighting flare.",
            audio_dialogue="Stop wasting 6 hours editing every single podcast episode manually.",
            shot_type="Extreme Close-Up",
            sound_fx="Whoosh + Sub-bass drop",
            b_roll_tags=["timeline_error", "stressed_creator"],
        ),
        ScriptBeat(
            beat_type=BeatType.TENSION,
            title="The Bottleneck Breakdown",
            duration_s=4.5,
            visual_direction="Medium shot of creator turning to camera, holding mic. Screen recording of tedious cut-points on side screen.",
            audio_dialogue="Most studios fail because their workflow is slow, expensive, and burns out their editors before scaling.",
            shot_type="Medium Shot",
            sound_fx="Vinyl scratch / Tension drone",
            b_roll_tags=["workflow_friction", "empty_studio"],
        ),
        ScriptBeat(
            beat_type=BeatType.VALUE,
            title="The Low-VRAM Local Engine",
            duration_s=5.0,
            visual_direction="Screen capture showing FrameX CLI running audio chunking and depth keying on a 4GB GPU.",
            audio_dialogue="With FrameX AI Studio, low-VRAM local models auto-detect viral hooks and key backgrounds in seconds.",
            shot_type="Over-The-Shoulder / Screen Capture",
            sound_fx="Digital interface clicks + upbeat synth bed",
            b_roll_tags=["terminal_speed", "clean_keyframes"],
        ),
        ScriptBeat(
            beat_type=BeatType.VALUE,
            title="Production Proof & Metric",
            duration_s=4.0,
            visual_direction="Split screen showing before and after viral retention graph leaping from 22% to 68%.",
            audio_dialogue="You get full production-grade shot lists and automated CRM tracking without cloud fees.",
            shot_type="Close-Up",
            sound_fx="Success chime",
            b_roll_tags=["analytics_dashboard", "smooth_cut"],
        ),
        ScriptBeat(
            beat_type=BeatType.CTA,
            title="Direct Action",
            duration_s=3.0,
            visual_direction="Direct eye-contact punch-in. Clean on-screen lower third displaying repository command.",
            audio_dialogue="Run 'pip install framex-ai-studio' today and build your automated studio.",
            shot_type="Close-Up (Center Framed)",
            sound_fx="Snap sound effect",
            b_roll_tags=["terminal_install"],
        ),
    ]

    total_duration = sum(b.duration_s for b in beats)
    audit = audit_storyboard_retention(beats)

    return Storyboard(
        title=f"FrameX Masterclass: {topic}",
        target_platform="Instagram Reels / TikTok / YouTube Shorts",
        beats=beats,
        total_duration_s=round(total_duration, 1),
        audit=audit,
    )
