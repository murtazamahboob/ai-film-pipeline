"""Tests for the director (shots) and the critic (review + revise)."""

import random

from filmpipeline import critic, director, script as script_mod
from filmpipeline.pipeline import default_bible, run_pipeline
from filmpipeline.story import expand_idea

IDEA = "A lighthouse keeper discovers the light has been answering back."


def _film_and_shots(target=90):
    bible = default_bible()
    names = [c.name for c in bible.characters]
    film = expand_idea(IDEA, target, names)
    shots = {s.number: director.shot_list(s, random.Random(5000 + s.number))
             for s in film.scenes}
    return film, shots, bible


def test_shots_sum_to_scene_duration():
    for target in (60, 90, 120, 180):
        film, shots, _ = _film_and_shots(target)
        assert director.validate_shots(film.scenes, shots) == []


def test_film_opens_on_establishing_shot():
    film, shots, _ = _film_and_shots()
    assert shots[1][0].shot_type == "establishing"


def test_no_shot_over_six_or_under_one_and_half_seconds():
    film, shots, _ = _film_and_shots()
    for scene_shots in shots.values():
        for s in scene_shots:
            assert 1.5 <= s.duration_s <= 6.0


def test_midpoint_turn_ends_on_push_in_close_up():
    film, shots, _ = _film_and_shots()
    midpoint = next(s for s in film.scenes if s.beat == "Midpoint turn")
    last = shots[midpoint.number][-1]
    assert last.shot_type == "close-up"
    assert last.camera_move == "slow push-in"


def test_critic_passes_the_demo_film():
    film, shots, bible = _film_and_shots()
    lines = script_mod.build_script(film)
    review = critic.review(film, lines, bible=bible)
    assert review.passed
    assert review.mean >= 3.5
    assert set(review.scores) == set(critic.CRITERIA)


def test_critic_flags_an_overlong_scene_and_revise_fixes_it():
    film, shots, bible = _film_and_shots()
    film.scenes[0].duration_s = 40.0  # 33% of the film once retimed
    lines = script_mod.build_script(film)
    review = critic.review(film, lines, bible=bible)
    # One over-long scene costs a pacing point and is flagged by name...
    assert review.scores["pacing"] == 4.0
    assert any("pacing" in i and "scene 1" in i for i in review.issues)
    # ...and revise() rebalances it back under the 25% cap.
    fixed = critic.revise(film, review)
    assert fixed.scenes[0].duration_s <= fixed.total_seconds * 0.25 + 0.01
    assert fixed.total_seconds == fixed.target_seconds


def test_pipeline_critic_loop_converges():
    result = run_pipeline(IDEA)
    assert result["review"].passed
    assert result["passes"] <= critic.MAX_PASSES
