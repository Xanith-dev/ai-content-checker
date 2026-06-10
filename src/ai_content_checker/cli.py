"""Command-line interface for ai_content_checker.

Examples:
    # analyze a file
    ai-content-checker essay.txt

    # read from stdin and emit JSON
    cat essay.txt | ai-content-checker - --json

    # compare against reference/author samples
    ai-content-checker essay.txt --reference prior1.txt --reference prior2.txt
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .checker import AIChecker
from .report import render_json, render_text


def _read_source(source: str) -> str:
    if source == "-":
        return sys.stdin.read()
    return Path(source).read_text(encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ai-content-checker",
        description="Detect AI-generated text patterns (heuristic).",
    )
    parser.add_argument(
        "input",
        help="Path to a text file, or '-' to read from stdin.",
    )
    parser.add_argument(
        "-r",
        "--reference",
        action="append",
        default=[],
        metavar="FILE",
        help="Reference/author sample file (repeatable).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON instead of a text report.",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=None,
        metavar="PCT",
        help="Exit with code 2 if AI likelihood >= PCT (0-100).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        text = _read_source(args.input)
    except OSError as exc:
        print(f"error: could not read input: {exc}", file=sys.stderr)
        return 1

    references = []
    for ref in args.reference:
        try:
            references.append(_read_source(ref))
        except OSError as exc:
            print(f"error: could not read reference {ref}: {exc}", file=sys.stderr)
            return 1

    report = AIChecker().analyze(text, references or None)

    if args.json:
        print(render_json(report))
    else:
        print(render_text(report))

    if args.threshold is not None and report.ai_likelihood >= args.threshold:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
