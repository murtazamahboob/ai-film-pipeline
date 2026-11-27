"""CLI for the AI Film Pipeline: `filmpipe`."""

from __future__ import annotations

import argparse
import json
import sys

from . import audio, characters, pipeline, series as series_mod, story, subtitles

DEMO_IDEA = "A lighthouse keeper discovers the light has been answering back."


def _build_parser():
    p = argparse.ArgumentParser(
        prog="filmpipe",
        description="One-line idea -> finished 1-3 minute short film package.",
    )
    sub = p.add_subparsers(dest="command", required=True)

    d = sub.add_parser("demo", help="Run the built-in demo film and print the summary.")
    d.add_argument("--out", default=None, help="Write artefacts to this directory.")

    n = sub.add_parser("new", help="Make a film from a one-line idea.")
    n.add_argument("idea", help="One-line idea for the film.")
    n.add_argument("--seconds", type=int, default=90, help="Target runtime 60-180s.")
    n.add_argument("--out", default=None, help="Write artefacts to this directory.")

    b = sub.add_parser("beats", help="Print the beat sheet for an idea.")
    b.add_argument("idea")
    b.add_argument("--seconds", type=int, default=90)

    s = sub.add_parser("series", help="Series memory: recap or continuity check.")
    s.add_argument("--memory", required=True, help="Path to series memory JSON.")
    s.add_argument("--check", default=None, help="Path to a candidate episode JSON to check.")

    sub.add_parser("benchmark", help="Run the demo film 3 times and check determinism.")
    return p


def _print_summary(result):
    m = result["manifest"]
    c = m["critic"]
    print(f"Film: {m['title']}")
    print(f"Logline: {m['logline']}")
    print(f"Runtime: {m['runtime_s']}s — {m['scenes']} scenes, {m['shots']} shots, "
          f"{m['dialogue_lines']} dialogue lines")
    print(f"Critic: mean {c['mean']}/5, passed={c['passed']} after {c['passes']} pass(es)")
    for k, v in c["scores"].items():
        print(f"  {k}: {v}")
    for issue in c["issues"]:
        print(f"  issue: {issue}")
    print(f"Score: {audio.wav_duration_s(result['score_samples'])}s of synthesised audio")
    print(f"SRT cues: {len(result['srt'].strip().split(chr(10) + chr(10)))}")
    if result["srt_issues"]:
        print("SRT problems:", result["srt_issues"])


def main(argv=None):
    args = _build_parser().parse_args(argv)
    if args.command == "demo":
        result = pipeline.run_pipeline(DEMO_IDEA, out_dir=args.out)
        _print_summary(result)
        return 0
    if args.command == "new":
        result = pipeline.run_pipeline(args.idea, target_seconds=args.seconds, out_dir=args.out)
        _print_summary(result)
        return 0
    if args.command == "beats":
        film = story.expand_idea(args.idea, args.seconds)
        print(f"{film.title} — {film.total_seconds}s")
        for s in film.scenes:
            print(f"  {s.number}. [{s.act}] {s.beat} — {s.setting} ({s.duration_s}s, {s.mood})")
        return 0
    if args.command == "series":
        mem = series_mod.StoryMemory.load(args.memory)
        if args.check:
            with open(args.check, encoding="utf-8") as f:
                cand = series_mod.EpisodeRecord.from_dict(json.load(f))
            issues = mem.check_continuity(cand)
            print("continuity OK" if not issues else "continuity issues:")
            for i in issues:
                print(f"  - {i}")
            return 0 if not issues else 1
        print(mem.recap())
        return 0
    if args.command == "benchmark":
        first = pipeline.run_pipeline(DEMO_IDEA)
        ok = True
        for i in range(2, 4):
            again = pipeline.run_pipeline(DEMO_IDEA)
            same = (
                again["screenplay"] == first["screenplay"]
                and again["srt"] == first["srt"]
                and again["score_samples"] == first["score_samples"]
            )
            print(f"run {i}: deterministic={same}")
            ok = ok and same
        print("benchmark:", "PASS" if ok else "FAIL")
        return 0 if ok else 1
    return 2


if __name__ == "__main__":
    sys.exit(main())
