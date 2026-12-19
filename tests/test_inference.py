from conftest import omq

import pytest

from dlresults.inference import analyze_all
from dlresults.load import DataError, load


def run(make_data, results, **kw):
    db = load(make_data({"omq": omq(results, **kw)}))
    return analyze_all(db)["omq"]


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


def test_tight_upper_bound_counts_as_complete(make_data):
    a = run(make_data, """
        - params: { L: EL, Q: CQ }
          claim: in AC0
        - params: { L: ALC, Q: AQ }
          claim: in LogSpace
    """)
    c = a.cells[("EL", "CQ")]
    assert c.status == "complete" and c.tight_upper and c.summary == ["in AC0"]
    assert c.main_class == "AC0"
    assert a.cells[("ALC", "AQ")].status == "bounds"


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
    origin, move = up.supports[1].steps
    assert origin.kind == "origin" and origin.tuple == ("ALC", "UCQ")
    assert move.kind == "move" and move.frm == ("ALC", "UCQ") and move.tuple == ("EL", "CQ")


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


RULE = """
- name: data to combined
  easier: data
  harder: comb
"""


def two(make_data, data_results, comb_results, rules=RULE):
    d = make_data({"data": omq(data_results, pid="data"), "comb": omq(comb_results, pid="comb")},
                  rules=rules)
    return analyze_all(load(d))


def test_rule_transfers_upper_down_and_lower_up(make_data):
    a = two(make_data, """
        - params: { L: EL, Q: AQ }
          claim: P-hard
    """, """
        - params: { L: ALC, Q: UCQ }
          claim: in ExpTime
    """)
    # upper bound of comb at (ALC, UCQ) -> data at (ALC, UCQ) -> data at (EL, CQ)
    assert a["data"].cells[("EL", "CQ")].summary == ["P-hard", "in ExpTime"]
    sup = a["data"].cells[("EL", "CQ")].uppers[0].supports[0]
    assert [st.kind for st in sup.steps].count("rule") == 1
    assert sup.steps[0].problem.id == "comb"
    # lower bound of data -> comb, then up within comb
    assert a["comb"].cells[("ALCI", "UCQ")].summary == ["P-hard"]
    # nothing goes the wrong way
    assert a["comb"].cells[("ALCI", "UCQ")].uppers == []
    assert [b.text for b in a["data"].cells[("ALCI", "UCQ")].lowers] == ["P-hard"]
    assert a["comb"].cells[("EL", "AQ")].uppers[0].supports[0].steps[0].problem.id == "comb"


def test_rule_chain_and_constants(make_data):
    rules = RULE + """
- name: AQ case
  easier: aq
  harder: data
  params: { L: L, Q: { value: AQ } }
"""
    aq = """
id: aq
name: AQ answering
parameters:
  - { name: L, kind: logic, direction: monotone }
results: []
"""
    d = make_data({"data": omq("[]", pid="data"), "aq": aq,
                   "comb": omq("""
        - params: { L: ALC, Q: AQ }
          claim: in ExpTime
    """, pid="comb")}, rules=rules)
    a = analyze_all(load(d))
    cell = a["aq"].cells[("EL",)]
    assert cell.summary == ["in ExpTime"]
    kinds = [st.kind for st in cell.uppers[0].supports[0].steps]
    assert kinds.count("rule") == 2
    assert a["aq"].cells[("ALCI",)].status == "open"


def test_contradiction_across_rules(make_data):
    a = two(make_data, """
        - params: { L: EL, Q: AQ }
          claim: ExpTime-hard
    """, """
        - params: { L: ALC, Q: CQ }
          claim: in P
    """)
    for pid in ("data", "comb"):
        assert [i.kind for i in a[pid].issues if i.severity == "error"] == ["contradiction"]


def test_redundancy_via_rule(make_data):
    a = two(make_data, """
        - params: { L: EL, Q: AQ }
          claim: in ExpTime
    """, """
        - params: { L: ALC, Q: CQ }
          claim: in PSpace
    """)
    red = [i for i in a["data"].issues if i.kind == "redundant"]
    assert len(red) == 1 and "comb-r1" in red[0].message


@pytest.mark.parametrize("rules, msg", [
    ("- {easier: data, harder: nope}", "unknown problem 'nope'"),
    ("- {easier: data, harder: data}", "two different problems"),
    ("- {easier: data, harder: comb, params: {L: L}}", "'Q' of 'comb' is not mapped"),
    ("- {easier: data, harder: comb, params: {L: Q, Q: Q}}", "cannot be mapped"),
    ("- {easier: data, harder: comb, params: {L: X, Q: Q}}", "'X' is not a parameter"),
    ("- {easier: data, harder: comb, params: {L: L, Q: {value: FOO}}}", "unknown element 'FOO'"),
])
def test_rule_validation(make_data, rules, msg):
    d = make_data({"data": omq("[]", pid="data"), "comb": omq("[]", pid="comb")}, rules=rules)
    with pytest.raises(DataError) as e:
        load(d)
    assert msg in str(e.value) and "rule #1" in str(e.value)
