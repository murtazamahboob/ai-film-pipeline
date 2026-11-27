"""Tests for the screenplay and subtitles."""

from filmpipeline import script as script_mod, subtitles
from filmpipeline.pipeline import default_bible
from filmpipeline.story import expand_idea

IDEA = "A lighthouse keeper discovers the light has been answering back."


def _lines(target=90):
    bible = default_bible()
    names = [c.name for c in bible.characters]
    film = expand_idea(IDEA, target, names)
    return film, script_mod.build_script(film)


def test_dialogue_lines_fit_inside_their_scene():
    film, lines = _lines()
    spoken = [l for l in lines if l.kind == "dialogue"]
    assert len(spoken) == 8  # one per scene
    for line in spoken:
        assert line.end_s <= film.total_seconds
        assert line.duration_s >= 1.0


def test_script_timing_is_monotonic_and_within_runtime():
    film, lines = _lines()
    starts = [l.start_s for l in lines if l.kind == "dialogue"]
    assert starts == sorted(starts)
    last = max(l.end_s for l in lines)
    # The last line ends inside the final scene, after its dialogue beat
    # and before the scene's trailing action time.
    assert film.total_seconds - 10 < last <= film.total_seconds


def test_no_dialogue_line_over_25_words():
    _, lines = _lines()
    for line in lines:
        if line.kind == "dialogue":
            assert len(line.text.split()) <= 25


def test_screenplay_renders_with_headings_and_speakers():
    film, lines = _lines()
    text = script_mod.render_screenplay(film, lines)
    assert film.title.upper() in text
    assert "SCENE 1" in text
    assert "MARA" in text


def test_srt_timestamps_format():
    assert subtitles.format_timestamp(0) == "00:00:00,000"
    assert subtitles.format_timestamp(61.5) == "00:01:01,500"
    assert subtitles.format_timestamp(3661.25) == "01:01:01,250"


def test_srt_is_valid_and_numbered():
    _, lines = _lines()
    srt = subtitles.to_srt(lines)
    assert subtitles.validate_srt(srt) == []
    blocks = [b for b in srt.strip().split("\n\n") if b.strip()]
    assert len(blocks) == 8
    assert blocks[0].startswith("1\n")


def test_srt_validator_catches_overlap():
    bad = ("1\n00:00:01,000 --> 00:00:03,000\nMara: Hello\n\n"
           "2\n00:00:02,000 --> 00:00:04,000\nMara: Again\n")
    assert any("overlap" in i for i in subtitles.validate_srt(bad))


def test_srt_validator_catches_reversed_cue():
    bad = "1\n00:00:03,000 --> 00:00:01,000\nMara: Hello\n"
    assert any("ends before" in i for i in subtitles.validate_srt(bad))
