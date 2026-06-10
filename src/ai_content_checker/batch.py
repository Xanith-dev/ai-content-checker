"""Scan multiple files / directories and summarise AI-likelihood per document."""

from __future__ import annotations

import html
import json
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from .checker import AIChecker
from .report import DISCLAIMER
from .results import AnalysisReport

DEFAULT_EXTS = (".txt", ".md")


@dataclass
class BatchItem:
    path: str
    report: AnalysisReport | None = None
    error: str | None = None


def collect_files(
    inputs: Sequence[str],
    *,
    recursive: bool = False,
    exts: Sequence[str] = DEFAULT_EXTS,
) -> list[Path]:
    """Expand a mix of file and directory paths into a sorted file list.

    Directories are scanned for files whose suffix is in ``exts`` (top-level
    only unless ``recursive``). Files are included regardless of extension.
    """
    normalized = {e.lower() if e.startswith(".") else f".{e.lower()}" for e in exts}
    found: list[Path] = []
    seen: set[Path] = set()

    def add(p: Path) -> None:
        rp = p.resolve()
        if rp not in seen:
            seen.add(rp)
            found.append(p)

    for raw in inputs:
        path = Path(raw)
        if path.is_dir():
            globber = path.rglob("*") if recursive else path.glob("*")
            for child in globber:
                if child.is_file() and child.suffix.lower() in normalized:
                    add(child)
        elif path.is_file():
            add(path)
        # Non-existent paths are silently skipped here; the caller records them.
    return sorted(found, key=lambda p: str(p))


def scan(
    paths: Sequence[Path | str],
    reference_texts: Sequence[str] | None = None,
    checker: AIChecker | None = None,
) -> list[BatchItem]:
    checker = checker or AIChecker()
    items: list[BatchItem] = []
    for raw in paths:
        path = Path(raw)
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            items.append(BatchItem(path=str(path), error=str(exc)))
            continue
        report = checker.analyze(text, reference_texts)
        items.append(BatchItem(path=str(path), report=report))
    # Most AI-like first; errored items sink to the bottom.
    items.sort(
        key=lambda it: it.report.ai_likelihood if it.report else -1.0,
        reverse=True,
    )
    return items


def render_batch_text(items: list[BatchItem]) -> str:
    if not items:
        return "No files to analyze."
    width = max((len(it.path) for it in items), default=4)
    width = min(max(width, 4), 70)
    lines = [f"{'FILE':<{width}}  {'AI%':>6}  {'CONF':>5}  VERDICT"]
    lines.append("-" * (width + 30))
    for it in items:
        if it.error:
            lines.append(f"{it.path:<{width}}  {'ERR':>6}  {'-':>5}  {it.error}")
            continue
        assert it.report is not None
        r = it.report
        lines.append(
            f"{it.path:<{width}}  {r.ai_likelihood:6.1f}  "
            f"{r.confidence * 100:4.0f}%  {r.verdict}"
        )
    lines.append("-" * (width + 30))
    lines.append(f"Note: {DISCLAIMER}")
    return "\n".join(lines)


def render_batch_markdown(items: list[BatchItem]) -> str:
    lines = ["# AI Content Check — batch summary", ""]
    lines.append("| File | AI likelihood | Confidence | Verdict |")
    lines.append("| --- | ---: | ---: | --- |")
    for it in items:
        if it.error:
            lines.append(f"| `{it.path}` | error | — | {it.error} |")
            continue
        assert it.report is not None
        r = it.report
        lines.append(
            f"| `{it.path}` | {r.ai_likelihood:.1f}% | "
            f"{r.confidence * 100:.0f}% | {r.verdict} |"
        )
    lines.append("")
    lines.append(f"> {DISCLAIMER}")
    return "\n".join(lines)


def render_batch_json(items: list[BatchItem]) -> str:
    payload = []
    for it in items:
        entry: dict = {"path": it.path}
        if it.error:
            entry["error"] = it.error
        else:
            assert it.report is not None
            entry["report"] = it.report.to_dict()
        payload.append(entry)
    return json.dumps(payload, indent=2)


def render_batch_html(items: list[BatchItem]) -> str:
    rows = []
    for it in items:
        if it.error:
            rows.append(
                f"<tr><td><code>{html.escape(it.path)}</code></td>"
                f'<td class="num">err</td><td class="num">-</td>'
                f"<td>{html.escape(it.error)}</td></tr>"
            )
            continue
        assert it.report is not None
        r = it.report
        rows.append(
            f"<tr><td><code>{html.escape(it.path)}</code></td>"
            f'<td class="num">{r.ai_likelihood:.1f}%</td>'
            f'<td class="num">{r.confidence * 100:.0f}%</td>'
            f"<td>{html.escape(r.verdict)}</td></tr>"
        )
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>AI Content Check — batch</title>
<style>
body{{font-family:system-ui,Arial,sans-serif;max-width:900px;margin:2rem auto;padding:0 1rem;}}
table{{border-collapse:collapse;width:100%}}
th,td{{border:1px solid #ddd;padding:.5rem;text-align:left}}
th{{background:#f5f5f5}}
.num{{text-align:right;font-variant-numeric:tabular-nums}}
.note{{color:#666;font-size:.85rem;margin-top:1rem}}
</style></head><body>
<h1>AI Content Check — batch summary</h1>
<table>
<thead><tr><th>File</th><th class="num">AI likelihood</th><th class="num">Confidence</th><th>Verdict</th></tr></thead>
<tbody>
{chr(10).join(rows)}
</tbody>
</table>
<p class="note">{html.escape(DISCLAIMER)}</p>
</body></html>"""
