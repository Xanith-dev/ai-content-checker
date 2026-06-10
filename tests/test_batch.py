import json

from ai_content_checker.batch import (
    collect_files,
    render_batch_json,
    render_batch_markdown,
    render_batch_text,
    scan,
)


def _make_tree(tmp_path, ai_like, human_like):
    (tmp_path / "a.txt").write_text(ai_like, encoding="utf-8")
    (tmp_path / "b.md").write_text(human_like, encoding="utf-8")
    (tmp_path / "ignore.csv").write_text("a,b,c", encoding="utf-8")
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "c.txt").write_text(human_like, encoding="utf-8")
    return tmp_path


def test_collect_files_top_level(tmp_path, ai_like, human_like):
    _make_tree(tmp_path, ai_like, human_like)
    files = collect_files([str(tmp_path)])
    names = {f.name for f in files}
    assert names == {"a.txt", "b.md"}  # csv excluded, sub/ not recursed


def test_collect_files_recursive(tmp_path, ai_like, human_like):
    _make_tree(tmp_path, ai_like, human_like)
    files = collect_files([str(tmp_path)], recursive=True)
    names = {f.name for f in files}
    assert names == {"a.txt", "b.md", "c.txt"}


def test_collect_files_custom_ext(tmp_path, ai_like, human_like):
    _make_tree(tmp_path, ai_like, human_like)
    files = collect_files([str(tmp_path)], exts=["csv"])
    assert {f.name for f in files} == {"ignore.csv"}


def test_scan_sorts_ai_first(tmp_path, ai_like, human_like):
    _make_tree(tmp_path, ai_like, human_like)
    files = collect_files([str(tmp_path)], recursive=True)
    items = scan(files)
    assert items[0].path.endswith("a.txt")  # most AI-like first
    assert all(it.report is not None for it in items)


def test_scan_records_errors(tmp_path):
    items = scan([tmp_path / "missing.txt"])
    assert len(items) == 1
    assert items[0].error is not None
    assert items[0].report is None


def test_render_batch_text(tmp_path, ai_like, human_like):
    _make_tree(tmp_path, ai_like, human_like)
    items = scan(collect_files([str(tmp_path)]))
    out = render_batch_text(items)
    assert "VERDICT" in out
    assert "a.txt" in out


def test_render_batch_markdown_and_json(tmp_path, ai_like, human_like):
    _make_tree(tmp_path, ai_like, human_like)
    items = scan(collect_files([str(tmp_path)]))
    md = render_batch_markdown(items)
    assert md.startswith("# AI Content Check")
    data = json.loads(render_batch_json(items))
    assert isinstance(data, list)
    assert "report" in data[0]


def test_render_batch_text_empty():
    assert "No files" in render_batch_text([])
