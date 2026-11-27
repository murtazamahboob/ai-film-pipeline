"""Idea -> logline -> 3-act beat sheet -> scenes.

A one-line idea expands into an 8-beat structure across the classic three
acts. Scene durations are carved out of the target runtime (60-180 s) by
fixed beat weights, rounded to half seconds, with the final scene absorbing
the rounding remainder so the total is exact.
"""

from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass, field

MIN_SECONDS = 60
MAX_SECONDS = 180
DEFAULT_SECONDS = 90

# (beat name, act, weight of total runtime, purpose)
BEATS = (
    ("Opening image", "Setup", 0.08, "establish the world and its normal rhythm"),
    ("The spark", "Setup", 0.12, "the idea's central oddity appears"),
    ("Point of no return", "Setup", 0.10, "the hero commits and cannot go back"),
    ("First obstacle", "Confrontation", 0.15, "the world pushes back"),
    ("Midpoint turn", "Confrontation", 0.15, "a revelation flips what the hero believed"),
    ("Lowest point", "Confrontation", 0.15, "everything the hero tried has failed"),
    ("The answer", "Resolution", 0.13, "the hero uses what they learned, not force"),
    ("Closing image", "Resolution", 0.12, "the world, changed, in one quiet shot"),
)

MOODS = ("calm", "curious", "tense", "hopeful", "mysterious", "warm")

SETTING_POOL = (
    "lighthouse lamp room — night",
    "cliff path above the harbour — dawn",
    "village square — market morning",
    "keeper's cottage — lamplight",
    "rocky shore — low tide",
    "harbour wall — sea mist",
)


@dataclass
class Scene:
    number: int
    act: str
    beat: str
    setting: str
    summary: str
    characters: list
    duration_s: float
    mood: str


@dataclass
class Film:
    idea: str
    title: str
    logline: str
    target_seconds: int
    scenes: list = field(default_factory=list)

    @property
    def total_seconds(self) -> float:
        return round(sum(s.duration_s for s in self.scenes), 1)

    def validate(self) -> list:
        issues = []
        if not (MIN_SECONDS <= self.total_seconds <= MAX_SECONDS):
            issues.append(
                f"runtime {self.total_seconds}s outside {MIN_SECONDS}-{MAX_SECONDS}s"
            )
        if len(self.scenes) != len(BEATS):
            issues.append(f"expected {len(BEATS)} scenes, got {len(self.scenes)}")
        for s in self.scenes:
            if not s.characters:
                issues.append(f"scene {s.number} ({s.beat}) has no characters")
            if s.duration_s < 3:
                issues.append(f"scene {s.number} is under 3s — too short to read")
            if s.mood not in MOODS:
                issues.append(f"scene {s.number} has unknown mood {s.mood!r}")
        acts = [s.act for s in self.scenes]
        for act in ("Setup", "Confrontation", "Resolution"):
            if act not in acts:
                issues.append(f"missing act {act}")
        return issues


def _seed(idea: str) -> int:
    return int(hashlib.sha256(idea.strip().lower().encode("utf-8")).hexdigest()[:8], 16)


def _title_from_idea(idea: str) -> str:
    words = [w.strip(".,!?") for w in idea.split() if w.strip(".,!?")]
    core = " ".join(w.capitalize() for w in words[:4])
    return core or "Untitled Film"


def expand_idea(idea, target_seconds=DEFAULT_SECONDS, character_names=None, rng=None):
    """Expand a one-line idea into a full beat sheet with timed scenes."""
    if not idea or not idea.strip():
        raise ValueError("idea must be a non-empty line")
    if not (MIN_SECONDS <= target_seconds <= MAX_SECONDS):
        raise ValueError(f"target_seconds must be {MIN_SECONDS}-{MAX_SECONDS}")
    rng = rng or random.Random(_seed(idea))
    names = list(character_names or ["Mara"])
    title = _title_from_idea(idea)
    logline = (
        f"When {idea.strip().rstrip('.').lower()}, "
        f"{names[0]} must face what the world has been hiding — "
        f"in {target_seconds} seconds."
    )
    settings = rng.sample(SETTING_POOL * 2, len(BEATS))
    moods = rng.sample(MOODS * 2, len(BEATS))
    scenes = []
    assigned = 0.0
    for i, (beat, act, weight, purpose) in enumerate(BEATS):
        if i < len(BEATS) - 1:
            dur = round(target_seconds * weight * 2) / 2
        else:
            dur = round(target_seconds - assigned, 1)
        assigned += dur
        # Hero in every scene; a second character joins from the midpoint on.
        cast = [names[0]]
        if i >= 3 and len(names) > 1:
            cast.append(names[1])
        if i >= 5 and len(names) > 2:
            cast.append(names[2])
        scenes.append(Scene(
            number=i + 1,
            act=act,
            beat=beat,
            setting=settings[i],
            summary=f"{beat}: {purpose}.",
            characters=cast,
            duration_s=float(dur),
            mood=moods[i],
        ))
    return Film(
        idea=idea.strip(),
        title=title,
        logline=logline,
        target_seconds=target_seconds,
        scenes=scenes,
    )
