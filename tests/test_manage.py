"""The command line. No API calls."""
import manage
from tests.conftest import rate_card


def test_yes_indexes_what_the_file_says_without_asking(kb, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(manage, "KnowledgeBase", lambda: kb)
    good, bad = tmp_path / "v1.md", tmp_path / "bad.md"
    good.write_bytes(rate_card("1"))
    bad.write_bytes(b"# Notes\n\nThis file has no details at the top.\n")
    monkeypatch.setattr("sys.argv", ["manage.py", "add", "--yes", str(bad), str(good)])
    assert manage.main() == 1                                  # one file failed, the other was still added
    assert [r.file_name for r in kb.registry.revisions()] == ["v1.md"]
    assert "Missing or invalid: Document ID" in capsys.readouterr().err
