import json

from ai_content_checker import cli


def test_cli_text_output(tmp_path, capsys, ai_like):
    f = tmp_path / "essay.txt"
    f.write_text(ai_like, encoding="utf-8")
    code = cli.main([str(f)])
    out = capsys.readouterr().out
    assert code == 0
    assert "AI likelihood" in out
    assert "Verdict" in out


def test_cli_json_output(tmp_path, capsys, ai_like):
    f = tmp_path / "essay.txt"
    f.write_text(ai_like, encoding="utf-8")
    code = cli.main([str(f), "--json"])
    out = capsys.readouterr().out
    assert code == 0
    data = json.loads(out)
    assert "ai_likelihood" in data
    assert "patterns" in data


def test_cli_threshold_exit_code(tmp_path, ai_like):
    f = tmp_path / "essay.txt"
    f.write_text(ai_like, encoding="utf-8")
    # Threshold of 0 guarantees the "over threshold" exit code.
    assert cli.main([str(f), "--threshold", "0"]) == 2


def test_cli_with_references(tmp_path, capsys, ai_like, human_like):
    essay = tmp_path / "essay.txt"
    essay.write_text(ai_like, encoding="utf-8")
    ref = tmp_path / "ref.txt"
    ref.write_text(human_like, encoding="utf-8")
    code = cli.main([str(essay), "--reference", str(ref), "--json"])
    out = capsys.readouterr().out
    assert code == 0
    data = json.loads(out)
    assert data["patterns"]["paraphrasing"]["metrics"]["reference_count"] == 1


def test_cli_missing_file_returns_error():
    assert cli.main(["/nonexistent/path/file.txt"]) == 1


def test_cli_format_markdown(tmp_path, capsys, ai_like):
    f = tmp_path / "essay.txt"
    f.write_text(ai_like, encoding="utf-8")
    assert cli.main([str(f), "--format", "markdown"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("# AI Content Check")


def test_cli_format_html(tmp_path, capsys, ai_like):
    f = tmp_path / "essay.txt"
    f.write_text(ai_like, encoding="utf-8")
    assert cli.main([str(f), "-f", "html"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("<!DOCTYPE html>")


def test_cli_batch_directory(tmp_path, capsys, ai_like, human_like):
    (tmp_path / "a.txt").write_text(ai_like, encoding="utf-8")
    (tmp_path / "b.txt").write_text(human_like, encoding="utf-8")
    code = cli.main([str(tmp_path), "--format", "json"])
    out = capsys.readouterr().out
    assert code == 0
    data = json.loads(out)
    assert len(data) == 2
    assert {d["path"].split("/")[-1] for d in data} == {"a.txt", "b.txt"}


def test_cli_batch_recursive_and_threshold(tmp_path, ai_like, human_like):
    (tmp_path / "a.txt").write_text(human_like, encoding="utf-8")
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "b.txt").write_text(ai_like, encoding="utf-8")
    # Recursive finds the AI-like file; threshold 0 forces exit code 2.
    assert cli.main([str(tmp_path), "-R", "--threshold", "0"]) == 2


def test_cli_batch_no_matches(tmp_path, capsys):
    (tmp_path / "data.csv").write_text("a,b", encoding="utf-8")
    assert cli.main([str(tmp_path)]) == 1
    assert "no matching files" in capsys.readouterr().err


def test_cli_multiple_files_batch(tmp_path, capsys, ai_like, human_like):
    a = tmp_path / "a.txt"
    a.write_text(ai_like, encoding="utf-8")
    b = tmp_path / "b.txt"
    b.write_text(human_like, encoding="utf-8")
    code = cli.main([str(a), str(b)])
    out = capsys.readouterr().out
    assert code == 0
    assert "VERDICT" in out


def test_cli_highlight_text(tmp_path, capsys, ai_like):
    f = tmp_path / "essay.txt"
    f.write_text(ai_like, encoding="utf-8")
    assert cli.main([str(f), "--highlight"]) == 0
    out = capsys.readouterr().out
    assert "AI likelihood" in out
    assert "Flagged sections" in out


def test_cli_highlight_json(tmp_path, capsys, ai_like):
    f = tmp_path / "essay.txt"
    f.write_text(ai_like, encoding="utf-8")
    assert cli.main([str(f), "--highlight", "3", "--format", "json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert "report" in data
    assert "flagged_sections" in data
    assert len(data["flagged_sections"]) <= 3


def test_cli_highlight_html(tmp_path, capsys, ai_like):
    f = tmp_path / "essay.txt"
    f.write_text(ai_like, encoding="utf-8")
    assert cli.main([str(f), "--highlight", "-f", "html"]) == 0
    out = capsys.readouterr().out
    # Still a single well-formed document with the extra section inside <body>.
    assert out.startswith("<!DOCTYPE html>")
    assert out.rstrip().endswith("</html>")
    assert "Flagged sections" in out
