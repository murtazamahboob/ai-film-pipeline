"""Tests for idea expansion and beat structure."""

import pytest

from filmpipeline.story import BEATS, expand_idea


def test_expand_idea_total_matches_target():
    for target in (60, 90, 120, 180):
        film = expand_idea("A lighthouse keeper discovers the light has been answering back.",
                           target, ["Mara", "Old Finn"])
        assert film.total_seconds == target


def test_expand_idea_has_eight_beats_and_three_acts():
    film = expand_idea("A lighthouse keeper discovers the light has been answering back.",
                       90, ["Mara"])
    assert len(film.scenes) == len(BEATS) == 8
    assert [s.beat for s in film.scenes] == [b[0] for b in BEATS]
    assert {s.act for s in film.scenes} == {"Setup", "Confrontation", "Resolution"}


def test_expand_idea_is_deterministic():
    idea = "A lighthouse keeper discovers the light has been answering back."
    a = expand_idea(idea, 90, ["Mara", "Old Finn"])
    b = expand_idea(idea, 90, ["Mara", "Old Finn"])
    assert [(s.setting, s.mood, s.duration_s) for s in a.scenes] == \
           [(s.setting, s.mood, s.duration_s) for s in b.scenes]
    assert a.logline == b.logline


def test_expand_idea_validates_clean():
    film = expand_idea("A lighthouse keeper discovers the light has been answering back.",
                       90, ["Mara", "Old Finn", "The Light"])
    assert film.validate() == []


def test_expand_idea_rejects_empty_idea():
    with pytest.raises(ValueError):
        expand_idea("   ", 90, ["Mara"])


def test_expand_idea_rejects_out_of_range_runtime():
    with pytest.raises(ValueError):
        expand_idea("A keeper finds a door.", 30, ["Mara"])
    with pytest.raises(ValueError):
        expand_idea("A keeper finds a door.", 240, ["Mara"])


def test_hero_in_every_scene_second_character_joins_later():
    film = expand_idea("A lighthouse keeper discovers the light has been answering back.",
                       90, ["Mara", "Old Finn"])
    assert all("Mara" in s.characters for s in film.scenes)
    assert "Old Finn" not in film.scenes[0].characters
    assert "Old Finn" in film.scenes[-1].characters
