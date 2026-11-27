# AI Film Pipeline

**One-line idea → finished 1–3 minute short film package.**

Give it a single line — *"A lighthouse keeper discovers the light has been answering back"* — and it produces the whole production package: a character bible with an identity gate, a 3-act beat sheet, a timed screenplay, a shot list, a synthesised score, subtitles, and an SVG storyboard wall. Series mode carries story memory across episodes and flags continuity breaks.

Fully **offline, deterministic, stdlib-only** — no model, no API key, no real footage. Storyboard frames are deterministic SVG art, clearly labelled as such. Original characters only: never existing characters, brands, or living people.

## What makes it different

Most "AI film" tools promise rendered video and hand you a black box. This one does the part a small crew actually needs before shooting — and every step is checkable:

- **Character bible + identity gate** — every character is fixed (traits, palette, voice) before scene one. A new design is reduced to a 16-d feature vector and compared by cosine similarity; below 0.85 it is rejected as drifted, so the same character looks and sounds the same in every shot.
- **Director / critic loop** — the director breaks scenes into shots (1.5–6 s each, opening on an establishing shot, midpoint ending on a slow push-in close-up). The critic scores continuity, pacing, dialogue, character consistency and originality against measurable rules, and `revise()` mechanically fixes what it flags — up to 3 passes, no arguing.
- **Leitmotif score, synthesised from scratch** — each character gets a 4-note motif derived from their name; scenes are scored in their mood's scale with a pad and one sound effect, written as 16-bit mono WAV with the stdlib `wave` module.
- **Series mode with story memory** — a JSON memory of every episode's characters, locations and recap. A new episode is checked against it: trait changes, palette drift, role changes and skipped episode numbers are all flagged.
- **Honest about what it is** — it generates the pre-production + audio package for a short film. It does not claim to render real video.

## Demo

```bash
python demo.py
# Film: A Lighthouse Keeper Discovers
# Logline: When a lighthouse keeper discovers the light has been answering back, Mara must face what the world has been hiding — in 90 seconds.
# Runtime: 90.0s — 8 scenes, 29 shots, 8 dialogue lines
# Critic: mean 5.0/5, passed=True after 1 pass(es)
# Score: 90.0s of synthesised audio
# SRT cues: 8
```

## Install & use

```bash
pip install -e .
filmpipe demo
filmpipe new "A lighthouse keeper discovers the light has been answering back." --seconds 90 --out outputs
filmpipe beats "A lighthouse keeper discovers the light has been answering back."
filmpipe benchmark
filmpipe series --memory examples/sample_series.json
```

`filmpipe new ... --out outputs` writes five artefacts: `film.json` (manifest), `script.txt` (screenplay), `subtitles.srt`, `storyboard.html` (self-contained wall), `score.wav`.

## How it works

| Stage | Module | What it does |
|---|---|---|
| Character bible | `characters.py` | Traits, palette, voice; 16-d identity vector; gate at 0.85 |
| Beat sheet | `story.py` | 1 line → logline → 8 beats across 3 acts, timed to 60–180 s |
| Shot list | `director.py` | 2–5 shots/scene, 1.5–6 s each, exact duration split |
| Critic | `critic.py` | 5-criterion rubric (pass: mean ≥ 3.5, min ≥ 2.5) + mechanical revise |
| Screenplay | `script.py` | Timed lines at 150 wpm; action beats; screenplay render |
| Score | `audio.py` | Leitmotifs + mood scales + SFX, sine/harmonics + ADSR, WAV out |
| Subtitles | `subtitles.py` | SRT export + structural validation |
| Storyboard | `storyboard.py` | Deterministic SVG frames + self-contained HTML wall |
| Series | `series.py` | JSON story memory; continuity checks across episodes |
| Pipeline | `pipeline.py` | Runs every stage, critic loop, writes artefacts |

## Tests

```bash
python -m pytest -q   # 46 tests, all offline and deterministic
python demo.py --out outputs
```

## Project structure

```
ai-film-pipeline/
├── demo.py                  # demo runner
├── pyproject.toml           # pip install -e .  (console script: filmpipe)
├── requirements.txt         # stdlib only — no third-party deps
├── src/filmpipeline/
│   ├── characters.py        # bible + identity gate
│   ├── story.py             # beats
│   ├── director.py          # shots
│   ├── critic.py            # rubric + revise
│   ├── script.py             # screenplay
│   ├── audio.py             # score synthesis
│   ├── subtitles.py         # SRT
│   ├── storyboard.py        # SVG frames + HTML wall
│   ├── series.py            # story memory
│   ├── pipeline.py          # orchestrator
│   └── cli.py               # filmpipe CLI
├── tests/                   # 46 tests
└── examples/                # sample idea + sample series memory
```

## License

MIT — see `LICENSE`.
