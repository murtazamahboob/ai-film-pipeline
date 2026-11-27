"""Tests for the character bible and identity gate."""

from filmpipeline import characters
from filmpipeline.characters import (
    CharacterBible,
    cosine,
    identity_gate,
    make_character,
)


def _bible():
    return characters.CharacterBible(
        characters=[
            make_character("Mara", "lighthouse keeper", "hero",
                           ["stubborn", "curious", "loyal"], "harbour",
                           196, 150, "brass oil lamp", "Third-generation keeper."),
            make_character("Old Finn", "retired keeper", "mentor",
                           ["patient", "quiet", "hopeful"], "bone",
                           110, 110, "logbook of storms", "Kept the light forty years."),
        ],
        locations=["lighthouse", "village harbour"],
    )


def test_bible_validates_clean():
    assert _bible().validate() == []


def test_bible_catches_duplicate_names():
    b = _bible()
    b.characters.append(b.characters[0])
    assert any("duplicate" in i for i in b.validate())


def test_bible_catches_shared_palette():
    b = _bible()
    b.characters[1].palette = list(b.characters[0].palette)
    assert any("palette" in i for i in b.validate())


def test_bible_catches_bad_archetype():
    b = _bible()
    b.characters[0].archetype = "chosen-one"
    assert any("archetype" in i for i in b.validate())


def test_vector_is_deterministic_and_16d():
    c = _bible().characters[0]
    assert c.vector() == c.vector()
    assert len(c.vector()) == 16
    assert all(0.0 <= v <= 1.0 for v in c.vector())


def test_cosine_identical_is_one():
    c = _bible().characters[0]
    assert abs(cosine(c.vector(), c.vector()) - 1.0) < 1e-9


def test_identity_gate_passes_unchanged_design():
    b = _bible()
    same = make_character("Mara", "lighthouse keeper", "hero",
                          ["stubborn", "curious", "loyal"], "harbour",
                          196, 150, "brass oil lamp", "Third-generation keeper.")
    passed, sim, issues = identity_gate(b, same)
    assert passed and abs(sim - 1.0) < 1e-9 and issues == []


def test_identity_gate_rejects_drifted_palette_and_traits():
    b = _bible()
    drifted = make_character("Mara", "lighthouse keeper", "hero",
                             ["witty", "restless", "proud"], "ember",
                             196, 150, "brass oil lamp", "Third-generation keeper.")
    passed, sim, issues = identity_gate(b, drifted)
    assert not passed
    assert sim < 0.85
    assert any("drifted" in i for i in issues)


def test_identity_gate_rejects_archetype_change():
    b = _bible()
    changed = make_character("Mara", "lighthouse keeper", "rival",
                             ["stubborn", "curious", "loyal"], "harbour",
                             196, 150, "brass oil lamp", "Third-generation keeper.")
    passed, _, issues = identity_gate(b, changed)
    assert not passed
    assert any("archetype" in i for i in issues)


def test_identity_gate_allows_new_character():
    b = _bible()
    new = make_character("Wren", "harbour child", "outsider",
                         ["curious", "brave"], "meadow",
                         260, 170, "paper boat", "Sells shells at the market.")
    passed, sim, issues = identity_gate(b, new)
    assert passed and sim == 1.0 and issues == []
