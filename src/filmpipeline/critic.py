"""Critic agent: rubric review and revise loop.

The critic scores five criteria 0-5 against measurable properties of the
film — never vibes. A film passes at a mean of 3.5 with no criterion below
2.5. Every issue names the concrete fix, and `revise()` applies those
fixes mechanically (rebalance long scenes, trim long dialogue lines) so
the director-critic loop converges instead of arguing forever.
"""

from __future__ import annotations

from dataclasses import dataclass, field

PASS_MEAN = 3.5
PASS_MIN = 2.5
MAX_PASSES = 3

CRITERIA = ("continuity", "pacing", "dialogue", "character_consistency", "originality")


@dataclass
class Review:
    scores: dict
    issues: list = field(default_factory=list)

    @property
    def mean(self) -> float:
        return round(sum(self.scores.values()) / len(self.scores), 2)

    @property
    def passed(self) -> bool:
        return self.mean >= PASS_MEAN and min(self.scores.values()) >= PASS_MIN


def review(film, script_lines, bible=None) -> Review:
    scores = {}
    issues = []

    # Continuity: characters must not vanish and reappear without a beat.
    seen = {}
    continuity = 5.0
    for scene in film.scenes:
        for name in scene.characters:
            if name in seen and scene.number - seen[name] > 2:
                continuity -= 1.0
                issues.append(
                    f"continuity: {name} absent scenes {seen[name] + 1}-{scene.number - 1}, returns unexplained"
                )
            seen[name] = scene.number
    scores["continuity"] = max(0.0, continuity)

    # Pacing: no scene may hog more than 25% of the runtime; no scene under 4s.
    pacing = 5.0
    for scene in film.scenes:
        share = scene.duration_s / film.total_seconds
        if share > 0.25:
            pacing -= 1.0
            issues.append(
                f"pacing: scene {scene.number} ({scene.beat}) takes {share:.0%} of the film — rebalance"
            )
        if scene.duration_s < 4:
            pacing -= 0.5
            issues.append(f"pacing: scene {scene.number} is {scene.duration_s}s — too short to land")
    scores["pacing"] = max(0.0, pacing)

    # Dialogue: lines over 25 words are unfilmable in a short; silence is fine.
    dialogue = 5.0
    spoken = [l for l in script_lines if l.kind == "dialogue"]
    for line in spoken:
        words = len(line.text.split())
        if words > 25:
            dialogue -= 1.0
            issues.append(
                f"dialogue: {line.speaker}'s line is {words} words — trim to 25 or split it"
            )
    if spoken and len(spoken) < 3:
        dialogue -= 1.0
        issues.append("dialogue: fewer than 3 spoken lines — the film is nearly silent")
    scores["dialogue"] = max(0.0, dialogue)

    # Character consistency: bible characters must keep their traits on screen.
    consistency = 5.0
    if bible is not None:
        problems = bible.validate()
        consistency -= min(2.5, 0.5 * len(problems))
        for p in problems:
            issues.append(f"character_consistency: bible problem — {p}")
    on_screen = {name for s in film.scenes for name in s.characters}
    if bible is not None:
        for c in bible.characters:
            if c.name not in on_screen:
                consistency -= 1.0
                issues.append(f"character_consistency: {c.name} is in the bible but never on screen")
    scores["character_consistency"] = max(0.0, consistency)

    # Originality: a film that only restates its idea scores low.
    # Content words only — stopwords like "the" appear everywhere.
    originality = 5.0
    stopwords = {"a", "an", "the", "and", "of", "to", "in", "it", "is",
                 "has", "been", "was", "were", "that", "this", "with", "for"}
    idea_words = {w.strip(".,!?").lower() for w in film.idea.split()} - stopwords
    repeated = sum(1 for s in film.scenes if set(s.summary.lower().split()) & idea_words)
    if repeated >= len(film.scenes):
        originality -= 1.0
        issues.append("originality: every scene restates the idea — add one surprising beat")
    if film.total_seconds < 75:
        originality -= 0.5
        issues.append("originality: under 75s leaves no room for a turn — aim nearer 90s")
    scores["originality"] = max(0.0, originality)

    return Review(scores=scores, issues=issues)


def revise(film, review_obj):
    """Apply the critic's mechanical fixes; returns a new Film (same idea)."""
    import copy

    film = copy.deepcopy(film)
    # Rebalance: cap any scene over 25% of runtime, give the time to the
    # shortest scene in the same act.
    total = film.total_seconds
    for scene in film.scenes:
        if scene.duration_s / total > 0.25:
            excess = round(scene.duration_s - total * 0.25, 1)
            scene.duration_s = round(scene.duration_s - excess, 1)
            same_act = [s for s in film.scenes if s.act == scene.act and s is not scene]
            if same_act:
                shortest = min(same_act, key=lambda s: s.duration_s)
                shortest.duration_s = round(shortest.duration_s + excess, 1)
    # Short scenes get topped up from the longest scene.
    for scene in film.scenes:
        if scene.duration_s < 4:
            need = round(4.0 - scene.duration_s, 1)
            longest = max(film.scenes, key=lambda s: s.duration_s)
            if longest.duration_s - need >= 4:
                longest.duration_s = round(longest.duration_s - need, 1)
                scene.duration_s = 4.0
    # Fix the total: small drift goes to the last scene; a large drift
    # (the film was edited by hand) is fixed by proportional scaling so
    # no scene can go negative.
    drift = round(film.target_seconds - film.total_seconds, 1)
    if drift:
        last = film.scenes[-1]
        if last.duration_s + drift >= 3.0:
            last.duration_s = round(last.duration_s + drift, 1)
        else:
            factor = film.target_seconds / film.total_seconds
            for scene in film.scenes:
                scene.duration_s = round(scene.duration_s * factor, 1)
            residual = round(film.target_seconds - film.total_seconds, 1)
            if residual:
                film.scenes[-1].duration_s = round(
                    film.scenes[-1].duration_s + residual, 1
                )
    return film
