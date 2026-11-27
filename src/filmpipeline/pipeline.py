"""Pipeline: run one idea through every stage, with a critic loop.

`run_pipeline` is the whole film factory: bible -> beats -> shots ->
script -> critic review (revise up to 3 passes) -> score -> subtitles ->
storyboard. It returns a manifest dict and, when `out_dir` is given,
writes every artefact to disk.
"""

from __future__ import annotations

import json
import random
from pathlib import Path

from . import audio, characters, critic, director, script as script_mod, series as series_mod, story, storyboard, subtitles


def default_bible():
    """The demo series' bible: original characters only."""
    return characters.CharacterBible(
        characters=[
            characters.make_character(
                "Mara", "lighthouse keeper", "hero",
                ["stubborn", "curious", "loyal"], "harbour",
                196, 150, "brass oil lamp",
                "Third-generation keeper; has never missed a night.",
            ),
            characters.make_character(
                "Old Finn", "retired keeper", "mentor",
                ["patient", "quiet", "hopeful"], "bone",
                110, 110, "logbook of storms",
                "Kept the light for forty years and never spoke of what it said.",
            ),
            characters.make_character(
                "The Light", "the lamp itself", "guardian",
                ["patient", "mysterious", "gentle"], "dusk",
                320, 90, "a blink that is not a blink",
                "Not a machine. Something that learned to speak in flashes.",
            ),
        ],
        locations=["lighthouse", "cliff path", "village harbour"],
    )


def run_pipeline(idea, target_seconds=90, bible=None, memory=None, out_dir=None):
    bible = bible or default_bible()
    bible_issues = bible.validate()
    if bible_issues:
        raise ValueError(f"character bible invalid: {bible_issues}")

    names = [c.name for c in bible.characters]
    film = story.expand_idea(idea, target_seconds, character_names=names)
    film_issues = film.validate()
    if film_issues:
        raise ValueError(f"beat sheet invalid: {film_issues}")

    shots_by_scene = {}
    for scene in film.scenes:
        shots_by_scene[scene.number] = director.shot_list(
            scene, random.Random(5000 + scene.number)
        )
    shot_issues = director.validate_shots(film.scenes, shots_by_scene)
    if shot_issues:
        raise ValueError(f"shot list invalid: {shot_issues}")

    lines = script_mod.build_script(film)
    review = critic.review(film, lines, bible=bible)
    passes = 1
    while not review.passed and passes < critic.MAX_PASSES:
        film = critic.revise(film, review)
        for scene in film.scenes:
            shots_by_scene[scene.number] = director.shot_list(
                scene, random.Random(5000 + scene.number)
            )
        lines = script_mod.build_script(film)
        review = critic.review(film, lines, bible=bible)
        passes += 1

    samples = audio.compose_score(film, character_names=names)
    srt = subtitles.to_srt(lines)
    srt_issues = subtitles.validate_srt(srt)
    wall = storyboard.storyboard_wall(film, shots_by_scene, bible=bible)
    screenplay = script_mod.render_screenplay(film, lines)

    manifest = {
        "title": film.title,
        "idea": film.idea,
        "logline": film.logline,
        "runtime_s": film.total_seconds,
        "target_s": target_seconds,
        "scenes": len(film.scenes),
        "shots": sum(len(v) for v in shots_by_scene.values()),
        "dialogue_lines": sum(1 for l in lines if l.kind == "dialogue"),
        "critic": {
            "scores": review.scores,
            "mean": review.mean,
            "passed": review.passed,
            "passes": passes,
            "issues": review.issues,
        },
        "characters": names,
        "locations": list(bible.locations),
    }

    if out_dir is not None:
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        (out / "film.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        (out / "script.txt").write_text(screenplay, encoding="utf-8")
        (out / "subtitles.srt").write_text(srt, encoding="utf-8")
        (out / "storyboard.html").write_text(wall, encoding="utf-8")
        audio.write_wav(out / "score.wav", samples)
        manifest["outputs"] = {
            "film": "film.json", "script": "script.txt",
            "subtitles": "subtitles.srt", "storyboard": "storyboard.html",
            "score": "score.wav",
        }

    return {
        "film": film,
        "bible": bible,
        "shots_by_scene": shots_by_scene,
        "script_lines": lines,
        "review": review,
        "passes": passes,
        "score_samples": samples,
        "srt": srt,
        "srt_issues": srt_issues,
        "storyboard_html": wall,
        "screenplay": screenplay,
        "manifest": manifest,
    }
