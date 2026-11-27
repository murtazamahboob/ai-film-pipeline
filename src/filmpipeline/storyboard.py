"""Storyboard: deterministic SVG frames and an HTML storyboard wall.

Frames are vector art, not rendered footage — labelled as such everywhere.
Each shot gets one frame: sky and ground in the scene's mood palette, a
sun or moon, and one silhouette per on-screen character in that
character's bible palette colour. The wall is a single self-contained HTML
file with the frames embedded inline.
"""

from __future__ import annotations

import html

MOOD_SKY = {
    "calm": "#a8dadc", "curious": "#ffe66d", "tense": "#6d6875",
    "hopeful": "#ffd6a5", "mysterious": "#3d348b", "warm": "#ffb703",
}
MOOD_GROUND = {
    "calm": "#457b9d", "curious": "#8ac926", "tense": "#2b2d42",
    "hopeful": "#b5838d", "mysterious": "#191638", "warm": "#7f4f24",
}
MOOD_CELESTIAL = {
    "calm": "#f1faee", "curious": "#ff9f1c", "tense": "#e0fbfc",
    "hopeful": "#fff3b0", "mysterious": "#e0aaff", "warm": "#fff8e7",
}

W, H = 480, 270


def frame_svg(shot, scene, bible=None) -> str:
    sky = MOOD_SKY[scene.mood]
    ground = MOOD_GROUND[scene.mood]
    celestial = MOOD_CELESTIAL[scene.mood]
    label = html.escape(
        f"S{scene.number}.{shot.shot_number} {shot.shot_type} — {shot.camera_move} ({shot.duration_s}s)"
    )
    setting = html.escape(scene.setting)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        f'<rect width="{W}" height="{H}" fill="{sky}"/>',
        f'<circle cx="400" cy="55" r="28" fill="{celestial}"/>',
        f'<rect y="190" width="{W}" height="{80}" fill="{ground}"/>',
    ]
    # One silhouette per character, coloured from the bible palette.
    for i, name in enumerate(shot.characters):
        x = 90 + i * 120
        colour = "#212529"
        if bible is not None:
            char = bible.get(name)
            if char is not None and char.palette:
                colour = char.palette[0]
        parts.append(f'<circle cx="{x}" cy="150" r="18" fill="{colour}"/>')
        parts.append(f'<rect x="{x - 16}" y="168" width="32" height="42" rx="8" fill="{colour}"/>')
        parts.append(
            f'<text x="{x}" y="235" font-size="12" text-anchor="middle" fill="#ffffff">'
            f"{html.escape(name)}</text>"
        )
    parts.append(
        f'<rect y="{H - 34}" width="{W}" height="34" fill="#000000" opacity="0.65"/>'
    )
    parts.append(
        f'<text x="10" y="{H - 12}" font-size="13" fill="#ffffff">{label}</text>'
    )
    parts.append(
        f'<text x="10" y="22" font-size="12" fill="#ffffff" opacity="0.85">{setting}</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts)


def storyboard_wall(film, shots_by_scene, bible=None) -> str:
    frames = []
    for scene in film.scenes:
        for shot in shots_by_scene.get(scene.number, []):
            frames.append(frame_svg(shot, scene, bible))
    wall = [
        "<!DOCTYPE html>",
        "<html><head><meta charset='utf-8'>",
        f"<title>Storyboard — {html.escape(film.title)}</title>",
        "<style>body{font-family:sans-serif;background:#111;color:#eee;margin:24px}"
        ".grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(480px,1fr));gap:16px}"
        "svg{width:100%;height:auto;display:block}</style></head><body>",
        f"<h1>Storyboard — {html.escape(film.title)}</h1>",
        f"<p>{html.escape(film.logline)}</p>",
        "<p><em>Frames are deterministic SVG storyboard art, not rendered footage.</em></p>",
        "<div class='grid'>",
        *frames,
        "</div></body></html>",
    ]
    return "\n".join(wall)
