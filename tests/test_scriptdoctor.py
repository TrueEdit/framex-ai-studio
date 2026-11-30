"""Unit tests for framex.engines.scriptdoctor module."""

from framex.engines.scriptdoctor import (
    BeatType,
    RetentionAuditResult,
    ScriptBeat,
    Storyboard,
    audit_storyboard_retention,
    create_demo_storyboard,
)


def test_create_demo_storyboard():
    sb = create_demo_storyboard("AI Automation in Filmmaking")
    assert isinstance(sb, Storyboard)
    assert len(sb.beats) >= 4
    assert sb.total_duration_s > 0

    # Ensure 4-beat structure is present
    beat_types = {b.beat_type for b in sb.beats}
    assert BeatType.HOOK in beat_types
    assert BeatType.TENSION in beat_types
    assert BeatType.VALUE in beat_types
    assert BeatType.CTA in beat_types

    assert sb.audit is not None
    assert isinstance(sb.audit, RetentionAuditResult)
    assert sb.audit.overall_score >= 75
    assert sb.audit.passed is True


def test_empty_storyboard_audit():
    audit = audit_storyboard_retention([])
    assert audit.overall_score == 0
    assert audit.passed is False
    assert "Empty storyboard" in audit.verdict


def test_missing_hook_penalty():
    # Storyboard with only Value and CTA
    beats = [
        ScriptBeat(
            beat_type=BeatType.VALUE,
            title="Value Beat",
            duration_s=10.0,
            visual_direction="Showing tutorial.",
            audio_dialogue="Here is how to do it.",
            shot_type="Screen Recording",
        ),
        ScriptBeat(
            beat_type=BeatType.CTA,
            title="CTA Beat",
            duration_s=3.0,
            visual_direction="Face to camera.",
            audio_dialogue="Follow for more.",
            shot_type="Medium Close-Up",
        ),
    ]
    audit = audit_storyboard_retention(beats)
    assert audit.hook_score == 0
    assert any("Missing HOOK" in r for r in audit.recommendations)


def test_overlong_hook_penalty():
    beats = [
        ScriptBeat(
            beat_type=BeatType.HOOK,
            title="Rambling Intro",
            duration_s=12.0,  # Far too long
            visual_direction="Person walking slowly.",
            audio_dialogue="Hello guys, today I wanted to tell you about something I noticed last year...",
            shot_type="Wide Shot",
        ),
        ScriptBeat(
            beat_type=BeatType.VALUE,
            title="Quick Tip",
            duration_s=4.0,
            visual_direction="Screen capture.",
            audio_dialogue="Use this tool.",
            shot_type="Screen Recording",
        ),
        ScriptBeat(
            beat_type=BeatType.CTA,
            title="CTA",
            duration_s=3.0,
            visual_direction="Face to camera.",
            audio_dialogue="Subscribe now.",
            shot_type="Close-Up",
        ),
    ]
    audit = audit_storyboard_retention(beats)
    assert audit.hook_score < 30
    assert any("Hook is too long" in r for r in audit.recommendations)


def test_shot_monotony_penalty():
    # All shots have same framing
    beats = [
        ScriptBeat(BeatType.HOOK, "H", 3.0, "V", "Hook text", "Wide Shot"),
        ScriptBeat(BeatType.TENSION, "T", 3.0, "V", "Tension text", "Wide Shot"),
        ScriptBeat(BeatType.VALUE, "V", 4.0, "V", "Value text", "Wide Shot"),
        ScriptBeat(BeatType.CTA, "C", 3.0, "V", "CTA text", "Wide Shot"),
    ]
    audit = audit_storyboard_retention(beats)
    assert audit.shot_variety_score < 10
    assert any("Monotonous framing" in r for r in audit.recommendations)


def test_storyboard_serialization():
    sb = create_demo_storyboard("Shorts Formula")
    data = sb.to_dict()
    assert isinstance(data, dict)
    assert data["title"] == sb.title
    assert len(data["beats"]) == len(sb.beats)
    assert "audit" in data
    assert data["audit"]["overall_score"] == sb.audit.overall_score
