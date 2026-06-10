# ai-content-checker

A dependency-free, heuristic toolkit for spotting AI-generated text. It looks at
*behavioral* writing patterns — burstiness, formulaic transitions, missing human
markers, cross-document reuse, structural uniformity — rather than matching
against a database, so it can flag "humanized" LLM output that slips past naive
matchers.

> **Important:** these are heuristics, not a trained classifier or ground truth.
> The output is **decision support for a human reviewer**, never proof of
> authorship. Do not use it to make high-stakes accusations on its own.

## Install

```bash
pip install -e ".[dev]"   # from a clone
```

Requires Python 3.9+ and has **no runtime dependencies** (stdlib only).

## Library usage

```python
from ai_content_checker import AIChecker

checker = AIChecker()
report = checker.analyze("Your text here ...")

print(report.ai_likelihood)        # 0..100 percentage
print(report.confidence)           # 0..1 (driven by sample size)
print(report.verdict)              # e.g. "likely AI-generated"
print(report["human_patterns"].summary)

# Optional: pass the author's prior writing / other submissions to enable
# cross-document reuse and author-consistency checks.
report = checker.analyze(text, reference_texts=[prior_essay, other_submission])
```

`analyze()` returns an `AnalysisReport` that behaves like a mapping of
detector-name -> `DetectionResult`. Each `DetectionResult` carries an
`ai_score` (0..1), a `confidence` (0..1), a one-line `summary`, raw `metrics`,
and concrete `examples`.

Batch scanning and report rendering are available too:

```python
from ai_content_checker import collect_files, scan, render_markdown

items = scan(collect_files(["./submissions"], recursive=True))
for it in items:                      # sorted most AI-like first
    print(it.path, it.report.ai_likelihood)

print(render_markdown(items[0].report))   # or render_html / render_json
```

## CLI

```bash
# analyze a single file (detailed per-detector report)
ai-content-checker essay.txt

# read stdin, emit JSON
cat essay.txt | ai-content-checker - --format json

# compare against author/reference samples
ai-content-checker essay.txt -r prior1.txt -r prior2.txt

# scan a whole folder (ranked summary, most AI-like first)
ai-content-checker ./submissions --recursive

# export reports in other formats
ai-content-checker essay.txt --format markdown
ai-content-checker ./submissions --format html > report.html

# pinpoint the most AI-like sentences (with offsets + reasons)
ai-content-checker essay.txt --highlight        # top 5
ai-content-checker essay.txt --highlight 10 --format json

# CI gate: exit code 2 when (max) likelihood >= 60%
ai-content-checker essay.txt --threshold 60
```

`--highlight [N]` (single-document mode) appends the top *N* most AI-like
sentences, each with character offsets and the reasons it was flagged. In
`json` the output becomes `{"report": ..., "flagged_sections": [...]}`; in the
other formats a "Flagged sections" block is appended.

**Modes:** a single file (or `-` for stdin) prints a detailed per-detector
report; multiple paths or a directory switches to **batch mode**, printing a
ranked summary table. Use `--recursive/-R` to descend into subdirectories and
`--ext .txt,.md` to control which files are picked up from directories.

**Formats** (`-f/--format`): `text` (default), `json`, `markdown`, `html`.
`--json` is kept as a shortcut for `--format json`.

Exit codes: `0` ok, `1` input error, `2` over `--threshold`.

## How it works

The score is a confidence-weighted blend of eight detectors:

| Detector | What it looks for |
| --- | --- |
| `repetitive_structures` | Repeated sentence openings and reused content n-grams |
| `sentence_complexity` | Low sentence-length **burstiness** (uniformity ⇒ AI-like) |
| `keyword_frequency` | Overuse of AI-favored vocabulary and single-word repetition |
| `transition_analysis` | Formulaic connectors ("Moreover,", "In conclusion,") |
| `human_patterns` | Absence of contractions, hedging, first-person, asides |
| `paraphrasing` | n-gram reuse / lexical overlap vs references; "humanized AI" mix |
| `structural_uniformity` | Even paragraph and section sizing |
| `contextual_consistency` | Stylometric distance from author samples; unsupported specifics |

Weights live in `ai_content_checker.scoring.DEFAULT_WEIGHTS` and can be
overridden per instance: `AIChecker(weights={...})`.

### Limitations / honesty

- It cannot verify facts. The "contextual" detector only *flags* precise
  statistics and citation-shaped strings as **candidates** for human
  fact-checking; it never asserts a claim is false.
- Short texts (< ~30 words / < a few sentences) yield low-confidence,
  near-neutral results by design.
- Heuristics can be gamed and can misfire on highly formal human writing
  (academic, legal). Always read the per-detector breakdown, not just the
  headline percentage.

## Development

```bash
pip install -e ".[dev]"
pytest          # tests
ruff check .    # lint
mypy            # type-check
```
