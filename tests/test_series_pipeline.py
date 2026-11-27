"""Tests for series memory and the end-to-end pipeline."""

import json

from filmpipeline import series as series_mod
from filmpipeline.characters import make_character
from filmpipeline.pipeline import default_bible, run_pipeline

IDEA = "A lighthouse keeper discovers the light has been answering back."


def _episode(number=1, traits=("stubborn", "curious", "loyal")):
    return series_mod.EpisodeRecord(
        number=number,
        title="The Answering Light",
        idea=IDEA,
        characters=[{"name": "Mara", "role": "lighthouse keeper",
                     "traits": list(traits), "palette": ["#1d3557"]}],
        locations=["lighthouse"],
        recap="Mara learns the light has been answering back.",
    )


def test_series_memory_recap_and_round_trip(tmp_path):
    mem = series_mod.StoryMemory("The Answering Light")
    mem.add_episode(_episode(1))
    mem.add_episode(_episode(2))
    assert "2 episode(s)" in mem.recap()
    path = tmp_path / "memory.json"
    mem.save(path)
    loaded = series_mod.StoryMemory.load(path)
    assert loaded.series_title == mem.series_title
    assert len(loaded.episodes) == 2
    assert loaded.episodes[1].number == 2


def test_series_memory_rejects_duplicate_episode_number():
    mem = series_mod.StoryMemory("The Answering Light")
    mem.add_episode(_episode(1))
    try:
        mem.add_episode(_episode(1))
    except ValueError as e:
        assert "already in memory" in str(e)
    else:
        raise AssertionError("duplicate episode number was accepted")


def test_continuity_flags_trait_change():
    mem = series_mod.StoryMemory("The Answering Light")
    mem.add_episode(_episode(1))
    cand = _episode(2, traits=("witty", "restless", "proud"))
    issues = mem.check_continuity(cand)
    assert any("traits changed" in i for i in issues)


def test_continuity_flags_skipped_episode_number():
    mem = series_mod.StoryMemory("The Answering Light")
    mem.add_episode(_episode(1))
    cand = _episode(4)
    issues = mem.check_continuity(cand)
    assert any("skips ahead" in i for i in issues)


def test_continuity_passes_for_a_clean_sequel():
    mem = series_mod.StoryMemory("The Answering Light")
    mem.add_episode(_episode(1))
    cand = _episode(2)
    assert mem.check_continuity(cand) == []



def test_pipeline_demo_is_fully_deterministic():
    first = run_pipeline(IDEA)
    second = run_pipeline(IDEA)
    assert first["screenplay"] == second["screenplay"]
    assert first["srt"] == second["srt"]
    assert first["score_samples"] == second["score_samples"]
    assert first["storyboard_html"] == second["storyboard_html"]
    assert first["manifest"] == second["manifest"]


def test_pipeline_manifest_values():
    result = run_pipeline(IDEA)
    m = result["manifest"]
    assert m["runtime_s"] == 90
    assert m["scenes"] == 8
    assert m["dialogue_lines"] == 8
    assert m["critic"]["passed"] is True
    assert m["characters"] == ["Mara", "Old Finn", "The Light"]
    assert result["srt_issues"] == []


def test_pipeline_writes_all_five_artefacts(tmp_path):
    result = run_pipeline(IDEA, out_dir=tmp_path)
    for name in ("film.json", "script.txt", "subtitles.srt", "storyboard.html", "score.wav"):
        assert (tmp_path / name).exists(), f"missing {name}"
    manifest = json.loads((tmp_path / "film.json").read_text(encoding="utf-8"))
    assert manifest["title"] == result["film"].title
    assert manifest["runtime_s"] == 90
