"""Character bible and identity gate.

A character bible fixes every character's look, voice and traits before a
single scene is written. The identity gate is the blueprint's consistency
check: a new character design is reduced to a deterministic 16-dimensional
feature vector (traits + palette + voice) and compared with the bible entry
by cosine similarity. A design that scores below the gate is rejected as
drifted — the same character must look and sound the same in every shot.
"""

from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass, field

GATE_THRESHOLD = 0.85
VECTOR_DIM = 16

ARCHETYPES = ("hero", "mentor", "trickster", "guardian", "outsider", "rival")

TRAIT_POOL = (
    "brave", "curious", "stubborn", "gentle", "witty", "patient",
    "restless", "loyal", "sceptical", "hopeful", "proud", "quiet",
)

PALETTES = {
    "harbour": ["#1d3557", "#457b9d", "#a8dadc", "#f1faee"],
    "ember": ["#3d0000", "#9d0208", "#e85d04", "#ffba08"],
    "meadow": ["#2d6a4f", "#40916c", "#95d5b2", "#d8f3dc"],
    "dusk": ["#240046", "#5a189a", "#c77dff", "#e0aaff"],
    "bone": ["#212529", "#495057", "#adb5bd", "#f8f9fa"],
}


@dataclass
class Character:
    name: str
    role: str
    archetype: str
    traits: list
    palette: list
    voice_pitch_hz: float
    voice_tempo_wpm: int
    signature_prop: str
    backstory: str

    def vector(self) -> list:
        """Deterministic 16-d feature vector from traits, palette and voice."""
        text = "|".join(
            [self.name, self.role, self.archetype]
            + sorted(self.traits)
            + self.palette
            + [str(self.voice_pitch_hz), str(self.voice_tempo_wpm)]
        )
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        vec = []
        for i in range(VECTOR_DIM):
            pair = digest[2 * i: 2 * i + 2]
            vec.append(int.from_bytes(pair, "big") / 65535.0)
        return vec


def cosine(a: list, b: list) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


@dataclass
class CharacterBible:
    characters: list = field(default_factory=list)
    locations: list = field(default_factory=list)
    visual_style: str = "hand-drawn flat colour, soft grain, warm light"

    def get(self, name: str):
        for c in self.characters:
            if c.name == name:
                return c
        return None

    def validate(self) -> list:
        """Return a list of bible problems; empty means the bible is sound."""
        issues = []
        names = [c.name for c in self.characters]
        if len(names) != len(set(names)):
            issues.append("duplicate character names in bible")
        if not self.characters:
            issues.append("bible has no characters")
        if len(self.characters) > 6:
            issues.append("more than 6 characters — a 1-3 minute film cannot hold them")
        for c in self.characters:
            if len(c.traits) < 2:
                issues.append(f"{c.name} has fewer than 2 traits")
            if c.archetype not in ARCHETYPES:
                issues.append(f"{c.name} has unknown archetype {c.archetype!r}")
            if not (80 <= c.voice_pitch_hz <= 400):
                issues.append(f"{c.name} voice pitch {c.voice_pitch_hz} Hz out of range")
            if not (90 <= c.voice_tempo_wpm <= 220):
                issues.append(f"{c.name} voice tempo {c.voice_tempo_wpm} wpm out of range")
            if len(c.palette) < 3:
                issues.append(f"{c.name} palette has fewer than 3 colours")
        palettes = [tuple(c.palette) for c in self.characters]
        if len(palettes) != len(set(palettes)):
            issues.append("two characters share an identical palette — they will blur together")
        if not self.locations:
            issues.append("bible has no locations")
        return issues


def identity_gate(bible: CharacterBible, candidate: Character):
    """Check a candidate design against the bible entry of the same name.

    Returns (passed, similarity, issues). A character with no bible entry
    is a new character, not drift — it passes with similarity 1.0.
    """
    original = bible.get(candidate.name)
    if original is None:
        return True, 1.0, []
    sim = cosine(original.vector(), candidate.vector())
    issues = []
    if sim < GATE_THRESHOLD:
        issues.append(
            f"{candidate.name} drifted from bible (similarity {sim:.2f} < {GATE_THRESHOLD})"
        )
    if candidate.archetype != original.archetype:
        issues.append(f"{candidate.name} archetype changed {original.archetype} -> {candidate.archetype}")
    if candidate.palette != original.palette:
        issues.append(f"{candidate.name} palette changed from bible")
    if candidate.voice_pitch_hz != original.voice_pitch_hz:
        issues.append(f"{candidate.name} voice pitch changed from bible")
    return (not issues), sim, issues


def make_character(name, role, archetype, traits, palette_name, pitch, tempo, prop, backstory):
    return Character(
        name=name,
        role=role,
        archetype=archetype,
        traits=list(traits),
        palette=list(PALETTES[palette_name]),
        voice_pitch_hz=float(pitch),
        voice_tempo_wpm=int(tempo),
        signature_prop=prop,
        backstory=backstory,
    )
