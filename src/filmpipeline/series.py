"""Series mode: story memory across episodes.

A series keeps one memory file: every episode's characters, locations and
a one-line recap. Before a new episode is accepted, `check_continuity`
compares it against memory and flags contradictions — a character whose
traits changed, a location that moved, or an episode number that skips.
The memory is plain JSON so it can be read, edited and versioned by hand.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field


@dataclass
class EpisodeRecord:
    number: int
    title: str
    idea: str
    characters: list
    locations: list
    recap: str

    def to_dict(self):
        return {
            "number": self.number,
            "title": self.title,
            "idea": self.idea,
            "characters": self.characters,
            "locations": self.locations,
            "recap": self.recap,
        }

    @classmethod
    def from_dict(cls, d):
        return cls(
            number=d["number"], title=d["title"], idea=d["idea"],
            characters=list(d["characters"]), locations=list(d["locations"]),
            recap=d["recap"],
        )


@dataclass
class StoryMemory:
    series_title: str
    episodes: list = field(default_factory=list)

    def add_episode(self, record: EpisodeRecord):
        if any(e.number == record.number for e in self.episodes):
            raise ValueError(f"episode {record.number} already in memory")
        self.episodes.append(record)
        self.episodes.sort(key=lambda e: e.number)

    def recap(self) -> str:
        if not self.episodes:
            return "No episodes yet."
        lines = [f"Series: {self.series_title} — {len(self.episodes)} episode(s)."]
        for e in self.episodes:
            lines.append(f"Ep {e.number} — {e.title}: {e.recap}")
        return "\n".join(lines)

    def check_continuity(self, candidate: EpisodeRecord) -> list:
        """Compare a candidate episode against memory; list contradictions."""
        issues = []
        if self.episodes:
            expected = max(e.number for e in self.episodes) + 1
            if candidate.number != expected:
                issues.append(
                    f"episode number {candidate.number} skips ahead — expected {expected}"
                )
        known_characters = {}
        known_locations = set()
        for e in self.episodes:
            for c in e.characters:
                known_characters.setdefault(c["name"], c)
            known_locations.update(e.locations)
        for c in candidate.characters:
            old = known_characters.get(c["name"])
            if old is None:
                continue
            if old["traits"] != c["traits"]:
                issues.append(
                    f"{c['name']} traits changed: {old['traits']} -> {c['traits']}"
                )
            if old["palette"] != c["palette"]:
                issues.append(f"{c['name']} palette changed from earlier episodes")
            if old["role"] != c["role"]:
                issues.append(f"{c['name']} role changed: {old['role']} -> {c['role']}")
        for loc in candidate.locations:
            if loc not in known_locations and self.episodes:
                issues.append(f"new location {loc!r} — confirm it belongs in this world")
        return issues

    def to_json(self) -> str:
        return json.dumps(
            {"series_title": self.series_title,
             "episodes": [e.to_dict() for e in self.episodes]},
            indent=2, sort_keys=True,
        )

    @classmethod
    def from_json(cls, text: str):
        data = json.loads(text)
        mem = cls(series_title=data["series_title"])
        mem.episodes = [EpisodeRecord.from_dict(e) for e in data.get("episodes", [])]
        return mem

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            f.write(self.to_json() + "\n")

    @classmethod
    def load(cls, path):
        with open(path, encoding="utf-8") as f:
            return cls.from_json(f.read())
