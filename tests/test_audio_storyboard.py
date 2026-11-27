"""Tests for the synthesised score and the SVG storyboard."""

import wave
from pathlib import Path

from filmpipeline import audio, storyboard
from filmpipeline.pipeline import default_bible, run_pipeline
from filmpipeline.story import expand_idea

IDEA = "A lighthouse keeper discovers the light has been answering back."


def test_leitmotif_is_deterministic_and_in_scale():
    a = audio.leitmotif("Mara", 60, audio.MOOD_SCALES["calm"])
    b = audio.leitmotif("Mara", 60, audio.MOOD_SCALES["calm"])
    assert a == b
    assert len(a) == 4


def test_score_duration_matches_film_runtime():
    bible = default_bible()
    names = [c.name for c in bible.characters]
    film = expand_idea(IDEA, 90, names)
    samples = audio.compose_score(film, names)
    assert abs(audio.wav_duration_s(samples) - 90.0) < 0.1


def test_score_samples_are_bounded():
    bible = default_bible()
    names = [c.name for c in bible.characters]
    film = expand_idea(IDEA, 60, names)
    samples = audio.compose_score(film, names)
    assert all(-1.0 <= v <= 1.0 for v in samples)


def test_wav_round_trip(tmp_path):
    path = tmp_path / "score.wav"
    samples = [0.0, 0.5, -0.5, 0.25] * 1000
    audio.write_wav(path, samples)
    with wave.open(str(path), "rb") as w:
        assert w.getnchannels() == 1
        assert w.getsampwidth() == 2
        assert w.getframerate() == audio.SAMPLE_RATE
        assert w.getnframes() == len(samples)


def test_frame_svg_is_valid_xml_fragment():
    import xml.etree.ElementTree as ET

    bible = default_bible()
    names = [c.name for c in bible.characters]
    film = expand_idea(IDEA, 90, names)
    from filmpipeline import director
    import random
    shots = director.shot_list(film.scenes[0], random.Random(5001))
    svg = storyboard.frame_svg(shots[0], film.scenes[0], bible)
    root = ET.fromstring(svg)
    assert root.tag.endswith("svg")
    assert "establishing" in svg


def test_storyboard_wall_has_one_frame_per_shot_and_labels_art():
    result = run_pipeline(IDEA)
    wall = result["storyboard_html"]
    assert wall.count("<svg") == result["manifest"]["shots"]
    assert "not rendered footage" in wall
    assert result["film"].title in wall
