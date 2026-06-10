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
