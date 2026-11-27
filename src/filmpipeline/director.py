"""Director: shot list, camera coverage and pacing.

Every scene is broken into shots that sum exactly to the scene's duration.
Coverage rules are explicit and checkable: the film opens on an
establishing shot, dialogue beats get close-ups, the midpoint turn gets a
slow push-in, and no single shot runs longer than 6 seconds in a short film.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

MAX_SHOT_SECONDS = 6.0
MIN_SHOT_SECONDS = 1.5

SHOT_TYPES = (
    "establishing", "wide", "medium", "close-up",
    "over-the-shoulder", "insert", "tracking", "aerial",
)

CAMERA_MOVES = (
    "static", "slow push-in", "slow pull-back", "pan left",
    "pan right", "tracking", "tilt up", "handheld",
)


@dataclass
class Shot:
    scene_number: int
    shot_number: int
    shot_type: str
    camera_move: str
    duration_s: float
    framing: str
    characters: list


def _split_duration(total: float, n: int, rng: random.Random) -> list:
    """Split total seconds into n shots, each 1.5-6.0s, summing exactly.

    Start from equal parts (always in range for the scene lengths this
    pipeline produces), then nudge neighbours by up to 0.5s where both
    stay in range, and absorb rounding drift into a part with headroom.
    """
    if n == 1:
        return [round(total, 1)]
    parts = [round(total / n, 1) for _ in range(n)]
    for _ in range(3 * n):
        i = rng.randrange(n - 1)
        delta = round(rng.uniform(-0.5, 0.5), 1)
        a, b = parts[i] + delta, parts[i + 1] - delta
        if MIN_SHOT_SECONDS <= a <= MAX_SHOT_SECONDS and MIN_SHOT_SECONDS <= b <= MAX_SHOT_SECONDS:
            parts[i], parts[i + 1] = a, b
    drift = round(total - sum(parts), 1)
    if drift:
        for i in range(n - 1, -1, -1):
            if MIN_SHOT_SECONDS <= parts[i] + drift <= MAX_SHOT_SECONDS:
                parts[i] = round(parts[i] + drift, 1)
                drift = 0.0
                break
    if drift:
        # Last resort: redistribute evenly again (drift is at most 0.1*n).
        parts = [round(total / n, 1) for _ in range(n)]
        parts[-1] = round(parts[-1] + round(total - sum(parts), 1), 1)
    return parts


def shot_list(scene, rng=None) -> list:
    rng = rng or random.Random(1000 + scene.number)
    # 1 shot per ~3 seconds, clamped to 2-5 shots per scene.
    n = max(2, min(5, int(round(scene.duration_s / 3.0))))
    durations = _split_duration(scene.duration_s, n, rng)
    shots = []
    for i, dur in enumerate(durations):
        if i == 0 and scene.number == 1:
            stype, move = "establishing", "slow pull-back"
        elif scene.beat == "Midpoint turn" and i == n - 1:
            stype, move = "close-up", "slow push-in"
        elif len(scene.characters) >= 2 and i % 2 == 1:
            stype, move = "over-the-shoulder", rng.choice(CAMERA_MOVES)
        elif i == n - 1:
            stype, move = rng.choice(["close-up", "medium"]), rng.choice(CAMERA_MOVES)
        else:
            stype, move = rng.choice(SHOT_TYPES), rng.choice(CAMERA_MOVES)
        framing = (
            f"{stype} on {', '.join(scene.characters)} — {scene.setting} "
            f"({scene.mood} light)"
        )
        shots.append(Shot(
            scene_number=scene.number,
            shot_number=i + 1,
            shot_type=stype,
            camera_move=move,
            duration_s=float(dur),
            framing=framing,
            characters=list(scene.characters),
        ))
    return shots


def validate_shots(scenes, shots_by_scene) -> list:
    issues = []
    for scene in scenes:
        shots = shots_by_scene.get(scene.number, [])
        if not shots:
            issues.append(f"scene {scene.number} has no shots")
            continue
        total = round(sum(s.duration_s for s in shots), 1)
        if total != round(scene.duration_s, 1):
            issues.append(
                f"scene {scene.number} shots sum to {total}s, scene is {scene.duration_s}s"
            )
        if shots[0].shot_type != "establishing" and scene.number == 1:
            issues.append("film does not open on an establishing shot")
        for s in shots:
            if s.duration_s > MAX_SHOT_SECONDS:
                issues.append(f"scene {scene.number} shot {s.shot_number} runs {s.duration_s}s — over 6s")
            if s.duration_s < MIN_SHOT_SECONDS:
                issues.append(f"scene {scene.number} shot {s.shot_number} runs {s.duration_s}s — under 1.5s")
    return issues
