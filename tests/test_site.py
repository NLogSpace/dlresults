from pathlib import Path

from conftest import omq

from dlresults.cli import main

ROOT = Path(__file__).resolve().parent.parent


def test_real_data_checks_and_builds(tmp_path, capsys):
    assert main(["check", "--data", str(ROOT / "data")]) == 0
    out = tmp_path / "site"
    assert main(["build", "--data", str(ROOT / "data"), "--out", str(out)]) == 0
    assert (out / "index.html").exists()
    assert (out / "static" / "style.css").exists()
    page = (out / "problems" / "omq-answering-data.html").read_text()
    assert "coNP" in page and 'id="cell-dialog"' in page
    assert "Related problems" in page and "by rule" in page
    assert "Data complexity is at most combined complexity" in (out / "about.html").read_text()


def test_check_fails_on_contradiction(make_data):
    d = make_data({"omq": omq("""
        - params: { L: EL, Q: CQ }
          claim: undecidable
        - params: { L: ALC, Q: UCQ }
          claim: in P
    """)})
    assert main(["check", "--data", str(d)]) == 1
    assert main(["check", "--data", str(make_data({"omq": omq("[]")}))]) == 0


def test_check_reports_validation_errors(make_data):
    d = make_data({"omq": omq("- params: { L: EL, Q: CQ }\n  claim: nonsense")})
    assert main(["check", "--data", str(d)]) == 2


def test_build_renders_issues(make_data, tmp_path):
    d = make_data({"omq": omq("""
        - params: { L: EL, Q: AQ }
          claim: ExpTime-hard
          source: { ref: lutz2008, where: "Thm. 1" }
        - params: { L: ALC, Q: CQ }
          claim: in P
    """)})
    out = tmp_path / "out"
    assert main(["build", "--data", str(d), "--out", str(out)]) == 0
    page = (out / "problems" / "omq.html").read_text()
    assert "Data issues" in page and "known separation P ⊊ ExpTime" in page
    assert "Lutz 2008</a>, Thm. 1" in page
    refs = (out / "references.html").read_text()
    assert "problems/omq.html#omq-r1" in refs
