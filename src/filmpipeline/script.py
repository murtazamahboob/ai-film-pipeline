"""Screenplay: timed script lines and screenplay rendering.

Dialogue is timed at 150 words per minute (2.5 words/second); action lines
get a fixed 2-second beat each. Every line carries start/end times so the
same timing drives the subtitles and the score.
"""

from __future__ import annotations

from dataclasses import dataclass

WORDS_PER_SECOND = 2.5
MAX_DIALOGUE_WORDS = 25
ACTION_BEAT_S = 2.0

DIALOGUE_BANK = {
    "Opening image": [
        ("{hero}", "Same sea. Same light. Same night."),
        ("{hero}", "I know every sound this tower makes."),
    ],
    "The spark": [
        ("{hero}", "That blink — that was not my lamp."),
        ("{hero}", "Something out there is answering."),
    ],
    "Point of no return": [
        ("{hero}", "If I climb up there, I cannot unsee it."),
        ("{hero}", "Then I climb."),
    ],
    "First obstacle": [
        ("{hero}", "The stairs are longer when you are afraid."),
        ("{other}", "Turn back, keeper. The light keeps its own counsel."),
    ],
    "Midpoint turn": [
        ("{other}", "It was never a warning. It was a question."),
        ("{hero}", "All these years — it was asking me back?"),
    ],
    "Lowest point": [
        ("{hero}", "I answered wrong. The light is going out."),
        ("{other}", "Then answer again. It is patient. It waits."),
    ],
    "The answer": [
        ("{hero}", "Not a signal. A hello. I will say it back."),
        ("{hero}", "One flash. Two. One. Like a heartbeat."),
    ],
    "Closing image": [
        ("{hero}", "The sea keeps its rhythm. So do I."),
        ("{hero}", "Same light. Different night."),
    ],
}


@dataclass
class ScriptLine:
    kind: str  # heading | action | dialogue | narration
    text: str
    speaker: str = ""
    start_s: float = 0.0
    end_s: float = 0.0

    @property
    def duration_s(self) -> float:
        return round(self.end_s - self.start_s, 2)


def _trim(text: str, limit: int = MAX_DIALOGUE_WORDS) -> str:
    words = text.split()
    if len(words) <= limit:
        return text
    return " ".join(words[:limit]) + "…"


def build_script(film, trim_long=True) -> list:
    """Build timed screenplay lines for the whole film."""
    lines = []
    clock = 0.0
    hero = film.scenes[0].characters[0]
    other = next(
        (n for s in film.scenes for n in s.characters if n != hero), hero
    )
    for scene in film.scenes:
        heading = f"SCENE {scene.number} — {scene.setting.upper()}"
        lines.append(ScriptLine("heading", heading, start_s=clock, end_s=clock))
        action = (
            f"{scene.summary} {', '.join(scene.characters)} present. "
            f"{scene.mood.capitalize()} light."
        )
        lines.append(ScriptLine("action", action, start_s=clock, end_s=clock + ACTION_BEAT_S))
        clock += ACTION_BEAT_S
        # One dialogue line per scene, timed to fit inside the scene.
        raw_lines = DIALOGUE_BANK.get(scene.beat, [])
        if raw_lines:
            speaker, text = raw_lines[scene.number % len(raw_lines)]
            speaker = hero if speaker == "{hero}" else other
            text = _trim(text) if trim_long else text
            words = len(text.split())
            dur = min(round(words / WORDS_PER_SECOND, 1), scene.duration_s - ACTION_BEAT_S)
            dur = max(dur, 1.0)
            lines.append(ScriptLine("dialogue", text, speaker=speaker, start_s=clock, end_s=clock + dur))
            clock += dur
        # Fill the rest of the scene with narration-free action time.
        remaining = round(scene.duration_s - (clock - sum(
            s.duration_s for s in film.scenes[: scene.number - 1]
        )), 1)
        if remaining > 0:
            clock += remaining
    return lines


def render_screenplay(film, lines) -> str:
    out = [film.title.upper(), "", f"Logline: {film.logline}", "",
           f"Runtime: {film.total_seconds}s — {len(film.scenes)} scenes", ""]
    for line in lines:
        if line.kind == "heading":
            out.append("")
            out.append(line.text)
            out.append("")
        elif line.kind == "action":
            out.append(line.text)
        elif line.kind == "dialogue":
            out.append(f"{line.speaker.upper()}")
            out.append(f"    {line.text}  [{line.start_s:.1f}s–{line.end_s:.1f}s]")
    return "\n".join(out) + "\n"
