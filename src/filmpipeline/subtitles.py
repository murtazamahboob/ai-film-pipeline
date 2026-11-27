"""Subtitles: timed dialogue lines -> SRT."""

from __future__ import annotations


def format_timestamp(seconds: float) -> str:
    if seconds < 0:
        raise ValueError("subtitle time cannot be negative")
    total_ms = int(round(seconds * 1000))
    hours, rem = divmod(total_ms, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def to_srt(lines) -> str:
    """Build an SRT document from timed dialogue lines only."""
    spoken = [l for l in lines if l.kind == "dialogue"]
    blocks = []
    for i, line in enumerate(spoken, start=1):
        speaker = f"{line.speaker}: " if line.speaker else ""
        blocks.append(
            f"{i}\n"
            f"{format_timestamp(line.start_s)} --> {format_timestamp(line.end_s)}\n"
            f"{speaker}{line.text}\n"
        )
    return "\n".join(blocks)


def validate_srt(text: str) -> list:
    """Check SRT structure; returns a list of problems (empty = valid)."""
    issues = []
    blocks = [b for b in text.strip().split("\n\n") if b.strip()]
    prev_end = -1.0
    for i, block in enumerate(blocks, start=1):
        parts = block.split("\n")
        if len(parts) < 3:
            issues.append(f"cue {i} has fewer than 3 lines")
            continue
        if parts[0].strip() != str(i):
            issues.append(f"cue {i} is numbered {parts[0].strip()!r}")
        if "-->" not in parts[1]:
            issues.append(f"cue {i} has no timing arrow")
            continue
        start, _, end = parts[1].partition(" --> ")
        try:
            s = _parse(start.strip())
            e = _parse(end.strip())
        except ValueError:
            issues.append(f"cue {i} has an unparsable timestamp")
            continue
        if e <= s:
            issues.append(f"cue {i} ends before it starts")
        if s < prev_end:
            issues.append(f"cue {i} overlaps the previous cue")
        prev_end = e
    return issues


def _parse(ts: str) -> float:
    hms, _, ms = ts.partition(",")
    h, m, s = (int(x) for x in hms.split(":"))
    return h * 3600 + m * 60 + s + int(ms) / 1000.0
