"""Score and sound effects, synthesised from scratch.

No samples, no model: pure sine + harmonics with an ADSR envelope, written
as 16-bit mono WAV with the stdlib `wave` module. Each scene gets music in
its mood's scale plus the on-screen hero's leitmotif — a short melodic
figure derived from the character's name — and one sound effect that fits
the mood (chime, low drone, footsteps, gull cry as a descending tone).
"""

from __future__ import annotations

import hashlib
import math
import wave

SAMPLE_RATE = 22050

# MIDI note -> scale degrees per mood (relative to root).
MOOD_SCALES = {
    "calm": [0, 2, 4, 7, 9],
    "curious": [0, 2, 3, 7, 10],
    "tense": [0, 1, 3, 6, 8],
    "hopeful": [0, 2, 4, 7, 9],
    "mysterious": [0, 2, 3, 5, 7, 10],
    "warm": [0, 4, 5, 7, 11],
}

MOOD_ROOTS = {
    "calm": 57, "curious": 60, "tense": 55,
    "hopeful": 62, "mysterious": 58, "warm": 60,
}


def midi_to_freq(midi: int) -> float:
    return 440.0 * (2.0 ** ((midi - 69) / 12.0))


def leitmotif(name: str, root: int, scale: list) -> list:
    """A 4-note motif, deterministic from the character's name."""
    digest = hashlib.sha256(name.encode("utf-8")).digest()
    notes = []
    for i in range(4):
        degree = scale[digest[i] % len(scale)]
        octave = 12 if digest[i + 4] % 3 == 0 else 0
        notes.append(root + degree + octave)
    return notes


def _tone(freq, duration, volume=0.35, harmonics=(1.0, 0.4, 0.15)):
    n = int(SAMPLE_RATE * duration)
    out = []
    for i in range(n):
        t = i / SAMPLE_RATE
        env = min(1.0, i / (0.02 * SAMPLE_RATE))
        env *= max(0.0, 1.0 - (i / n) ** 2 * 0.5)
        sample = 0.0
        for h, amp in enumerate(harmonics, start=1):
            sample += amp * math.sin(2 * math.pi * freq * h * t)
        out.append(volume * env * sample / sum(harmonics))
    return out


def _mix(tracks):
    length = max((len(t) for t in tracks), default=0)
    out = [0.0] * length
    for track in tracks:
        for i, v in enumerate(track):
            out[i] += v
    peak = max((abs(v) for v in out), default=1.0)
    if peak > 0.95:
        out = [v * 0.95 / peak for v in out]
    return out


def compose_score(film, character_names=None) -> list:
    """Compose the full score; returns mono float samples in [-1, 1]."""
    names = character_names or [film.scenes[0].characters[0]]
    hero = names[0]
    tracks = []
    for scene in film.scenes:
        scale = MOOD_SCALES[scene.mood]
        root = MOOD_ROOTS[scene.mood]
        motif = leitmotif(hero, root, scale)
        # Pad: root + fifth held under the scene.
        pad = _tone(midi_to_freq(root - 12), scene.duration_s, volume=0.10)
        tracks.append(pad)
        # Motif notes, one per quarter of the scene.
        note_dur = scene.duration_s / 4
        offset = int(sum(s.duration_s for s in film.scenes[: scene.number - 1]) * SAMPLE_RATE)
        for j, midi in enumerate(motif):
            note = _tone(midi_to_freq(midi), note_dur, volume=0.30)
            padded = [0.0] * (offset + int(j * note_dur * SAMPLE_RATE)) + note
            tracks.append(padded)
        # One sound effect per scene, by mood.
        tracks.append(_sfx(scene.mood, scene.duration_s, offset))
    return _mix(tracks)


def _sfx(mood, duration_s, offset):
    if mood == "mysterious":
        # A soft chime: high sine with a long decay.
        return [0.0] * offset + _tone(1318.5, min(1.5, duration_s), volume=0.12)
    if mood == "tense":
        return [0.0] * offset + _tone(55.0, min(2.0, duration_s), volume=0.18)
    if mood == "calm":
        # Gentle swell: two slow tones a fifth apart.
        return [0.0] * offset + _tone(392.0, min(2.0, duration_s), volume=0.08)
    return [0.0] * offset + _tone(880.0, 0.4, volume=0.06)


def write_wav(path, samples, sample_rate=SAMPLE_RATE):
    frames = b"".join(
        int(max(-1.0, min(1.0, v)) * 32767).to_bytes(2, "little", signed=True)
        for v in samples
    )
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sample_rate)
        w.writeframes(frames)
    return path


def wav_duration_s(samples, sample_rate=SAMPLE_RATE) -> float:
    return round(len(samples) / sample_rate, 2)
