from conftest import omq

from dlresults.inference import analyze
from dlresults.load import load


def run(make_data, results, **kw):
    db = load(make_data({"omq": omq(results, **kw)}))
    return analyze(db.problems[0], db.classes)


def test_transfer_includes_reflexive_components(make_data):
    # The example from the spec: (ALC, UCQ) in coNP gives (EL, UCQ), (ALC, CQ), (EL, CQ).
    a = run(make_data, """
        - params: { L: ALC, Q: UCQ }
          claim: in coNP
    """)
    for t in [("ALC", "UCQ"), ("EL", "UCQ"), ("ALC", "CQ"), ("EL", "CQ"), ("EL", "AQ")]:
        assert a.cells[t].summary == ["in coNP"], t
    for t in [("ALCI", "UCQ"), ("ELI", "AQ")]:
        assert a.cells[t].status == "open", t


def test_lower_bounds_go_up(make_data):
    a = run(make_data, """
        - params: { L: EL, Q: CQ }
          claim: NP-hard
    """)
    assert a.cells[("ALCI", "UCQ")].summary == ["NP-hard"]
    assert a.cells[("ALC", "CQ")].summary == ["NP-hard"]
    assert a.cells[("EL", "AQ")].status == "open"


def test_antitone_and_none(make_data):
    a = run(make_data, """
        - params: { L: ALC, Q: CQ }
          claim: in P
    """, ldir="antitone", qdir="none")
    assert a.cells[("ALCI", "CQ")].summary == ["in P"]
    assert a.cells[("EL", "CQ")].status == "open"
    assert a.cells[("ALC", "UCQ")].status == "open"


def test_best_bounds_and_completeness(make_data):
    a = run(make_data, """
        - params: { L: ALCI, Q: UCQ }
          claim: in PSpace
        - params: { L: ALC, Q: UCQ }
          claim: in coNP
        - params: { L: EL, Q: AQ }
          claim: coNP-hard
        - params: { L: EL, Q: AQ }
          claim: NP-hard
    """)
    assert a.cells[("ALC", "CQ")].summary == ["coNP-complete"]
    # incomparable lower bounds both show up
    assert a.cells[("ALCI", "UCQ")].summary == ["NP-hard", "coNP-hard", "in PSpace"]


def test_provenance_prefers_exact_and_lists_steps(make_data):
    a = run(make_data, """
        - params: { L: ALC, Q: UCQ }
          claim: in coNP
        - params: { L: EL, Q: CQ }
          claim: in coNP
    """)
    up = a.cells[("EL", "CQ")].uppers[0]
    assert [s.result.index for s in up.supports] == [1, 0]
    assert up.supports[0].exact and not up.supports[1].exact
    steps = [(p.name, here, there) for p, here, there in up.supports[1].steps]
    assert steps == [("L", "EL", "ALC"), ("Q", "CQ", "UCQ")]


def test_undecidable(make_data):
    a = run(make_data, """
        - params: { L: ELI, Q: CQ }
          claim: undecidable
        - params: { L: ALCI, Q: CQ }
          claim: ExpTime-hard
    """)
    c = a.cells[("ALCI", "UCQ")]
    assert c.status == "undecidable" and c.summary == ["undecidable"]


def test_contradiction_with_undecidable(make_data):
    a = run(make_data, """
        - params: { L: EL, Q: CQ }
          claim: undecidable
        - params: { L: ALC, Q: UCQ }
          claim: in ExpTime
    """)
    errors = [i for i in a.issues if i.severity == "error"]
    assert len(errors) == 1 and errors[0].kind == "contradiction"
    assert errors[0].tuples == [("EL", "CQ"), ("EL", "UCQ"), ("ALC", "CQ"), ("ALC", "UCQ")]
    assert a.cells[("ALC", "CQ")].issues


def test_contradiction_with_separation_and_collapse_warning(make_data):
    a = run(make_data, """
        - params: { L: EL, Q: AQ }
          claim: ExpTime-hard
        - params: { L: EL, Q: AQ }
          claim: in P
    """)
    assert [i.kind for i in a.issues if i.severity == "error"] == ["contradiction"]
    b = run(make_data, """
        - params: { L: EL, Q: AQ }
          claim: NP-hard
        - params: { L: EL, Q: AQ }
          claim: in P
    """)
    assert [i.kind for i in b.issues if i.severity != "info"][0] == "collapse"
    assert not [i for i in b.issues if i.severity == "error"]


def test_redundant_and_unsourced(make_data):
    a = run(make_data, """
        - params: { L: ALC, Q: UCQ }
          claim: in coNP
          source: { ref: lutz2008 }
        - params: { L: EL, Q: CQ }
          claim: in PSpace
          source: { text: folklore }
        - params: { L: EL, Q: AQ }
          claim: P-hard
    """)
    red = [i for i in a.issues if i.kind == "redundant"]
    assert len(red) == 1 and red[0].results[0].index == 1
    uns = [i for i in a.issues if i.kind == "unsourced"]
    assert len(uns) == 1 and uns[0].results[0].index == 2
