import textwrap
from pathlib import Path

import pytest

CLASSES = """
name: Complexity classes
elements: [AC0, LogSpace, NL, P, NP, coNP, PSpace, ExpTime, 2ExpTime]
inclusions:
  - [AC0, LogSpace, NL, P, NP, PSpace, ExpTime, 2ExpTime]
  - [P, coNP, PSpace]
separations:
  - [P, ExpTime]
tight_upper_bounds: [AC0]
"""
LOGICS = """
name: Logics
elements: [EL, ELI, ALC, ALCI]
inclusions:
  - [EL, ELI, ALCI]
  - [EL, ALC, ALCI]
"""
QLS = """
name: Query languages
elements: [AQ, CQ, UCQ]
inclusions:
  - [AQ, CQ, UCQ]
"""
BIB = """
@article{lutz2008, author = {Carsten Lutz}, title = {Some Title}, journal = {J}, year = 2008}
"""


@pytest.fixture
def make_data(tmp_path):
    """Create a data directory; `problems` maps problem ids to YAML strings."""
    counter = iter(range(1000))

    def make(problems: dict[str, str], classes=CLASSES, logics=LOGICS, qls=QLS, bib=BIB,
             rules: str | None = None) -> Path:
        d = tmp_path / f"data{next(counter)}"
        (d / "orders").mkdir(parents=True)
        (d / "problems").mkdir()
        (d / "orders" / "complexity_class.yaml").write_text(textwrap.dedent(classes))
        (d / "orders" / "logic.yaml").write_text(textwrap.dedent(logics))
        (d / "orders" / "query_language.yaml").write_text(textwrap.dedent(qls))
        (d / "references.bib").write_text(bib)
        if rules is not None:
            (d / "rules.yaml").write_text(textwrap.dedent(rules))
        for pid, text in problems.items():
            (d / "problems" / f"{pid}.yaml").write_text(textwrap.dedent(text))
        return d
    return make


def omq(results: str, ldir="monotone", qdir="monotone", pid="omq") -> str:
    return f"""
id: {pid}
name: OMQ answering {pid}
parameters:
  - {{ name: L, kind: logic, direction: {ldir} }}
  - {{ name: Q, kind: query_language, direction: {qdir} }}
results:
{textwrap.indent(textwrap.dedent(results).strip(), '  ')}
"""
