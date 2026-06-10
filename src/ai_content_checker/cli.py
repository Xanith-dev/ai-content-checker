"""Command-line interface for ai_content_checker.

Examples:
    # analyze a single file (detailed report)
    ai-content-checker essay.txt

    # read from stdin and emit JSON
    cat essay.txt | ai-content-checker - --format json

    # compare against reference/author samples
    ai-content-checker essay.txt -r prior1.txt -r prior2.txt

    # scan a folder of documents and print a ranked summary
    ai-content-checker ./submissions --recursive --format markdown
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path

from . import batch as batchmod
from .batch import BatchItem
from .checker import AIChecker
from .highlight import (
    flag_sentences,
    render_spans_html,
    render_spans_markdown,
    render_spans_text,
)
from .report import render_html, render_json, render_markdown, render_text
from .results import AnalysisReport


def _read_source(source: str) -> str:
    if source == "-":
        return sys.stdin.read()
    return Path(source).read_text(encoding="utf-8")


def build_parser():
    import argparse

    parser = argparse.ArgumentParser(
        prog="ai-content-checker",
        description="Detect AI-generated text patterns (heuristic).",
    )
    parser.add_argument(
        "input",
        nargs="+",
        help="Text file(s), director(ies), or '-' for stdin.",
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
        "-f",
        "--format",
        choices=["text", "json", "markdown", "html"],
        default="text",
        help="Output format (default: text).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Shortcut for --format json.",
    )
    parser.add_argument(
        "-R",
        "--recursive",
        action="store_true",
        help="Recurse into directories when scanning.",
    )
    parser.add_argument(
        "--ext",
        default=".txt,.md",
        metavar="EXTS",
        help="Comma-separated extensions to include from directories.",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=None,
        metavar="PCT",
        help="Exit with code 2 if (max) AI likelihood >= PCT (0-100).",
    )
    parser.add_argument(
        "--highlight",
        nargs="?",
        type=int,
        const=5,
        default=None,
        metavar="N",
        help="Single-doc mode: also show the top N most AI-like sentences "
        "with offsets/reasons (default 5).",
    )
    return parser


_SINGLE_RENDERERS: dict[str, Callable[[AnalysisReport], str]] = {
    "text": render_text,
    "json": render_json,
    "markdown": render_markdown,
    "html": render_html,
}
_BATCH_RENDERERS: dict[str, Callable[[list[BatchItem]], str]] = {
    "text": batchmod.render_batch_text,
    "json": batchmod.render_batch_json,
    "markdown": batchmod.render_batch_markdown,
    "html": batchmod.render_batch_html,
}


def _load_references(paths: list[str]) -> list[str] | None:
    refs = []
    for ref in paths:
        refs.append(_read_source(ref))
    return refs or None


def _render_single(
    report: AnalysisReport, text: str, fmt: str, highlight: int | None
) -> str:
    """Render a single-document report, optionally appending flagged sections."""
    if highlight is None:
        return _SINGLE_RENDERERS[fmt](report)

    spans = flag_sentences(text, top_n=highlight)
    if fmt == "json":
        import json

        payload = {
            "report": report.to_dict(),
            "flagged_sections": [s.to_dict() for s in spans],
        }
        return json.dumps(payload, indent=2)
    if fmt == "markdown":
        return render_markdown(report) + "\n\n" + render_spans_markdown(spans)
    if fmt == "html":
        return render_html(report).replace(
            "</body>", render_spans_html(spans) + "</body>"
        )
    return render_text(report) + "\n\n" + render_spans_text(spans)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    fmt = "json" if args.json else args.format

    try:
        references = _load_references(args.reference)
    except OSError as exc:
        print(f"error: could not read reference: {exc}", file=sys.stderr)
        return 1

    use_stdin = args.input == ["-"]
    exts = [e.strip() for e in args.ext.split(",") if e.strip()]

    # Single-document mode: exactly one input that is stdin or a single file
    # (not a directory). Otherwise fall back to batch mode.
    single_path = None
    if not use_stdin and len(args.input) == 1:
        p = Path(args.input[0])
        if p.is_file():
            single_path = p

    if use_stdin or single_path is not None:
        try:
            text = _read_source(args.input[0])
        except OSError as exc:
            print(f"error: could not read input: {exc}", file=sys.stderr)
            return 1
        report = AIChecker().analyze(text, references)
        print(_render_single(report, text, fmt, args.highlight))
        over = args.threshold is not None and report.ai_likelihood >= args.threshold
        return 2 if over else 0

    # Batch mode.
    files = batchmod.collect_files(args.input, recursive=args.recursive, exts=exts)
    if not files:
        print("error: no matching files found", file=sys.stderr)
        return 1
    items = batchmod.scan(files, references)
    print(_BATCH_RENDERERS[fmt](items))

    if args.threshold is not None:
        worst = max(
            (it.report.ai_likelihood for it in items if it.report),
            default=0.0,
        )
        if worst >= args.threshold:
            return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
