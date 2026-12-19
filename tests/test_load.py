import pytest
from conftest import omq

from dlresults.load import DataError, load


@pytest.mark.parametrize("results, msg", [
    ("- params: { L: XYZ, Q: CQ }\n  claim: in P", "unknown element 'XYZ'"),
    ("- params: { L: EL }\n  claim: in P", "missing ['Q']"),
    ("- params: { L: EL, Q: CQ, R: AQ }\n  claim: in P", "unknown ['R']"),
    ("- params: { L: EL, Q: CQ }\n  claim: in FOO", "unknown complexity class 'FOO'"),
    ("- params: { L: EL, Q: CQ }\n  claim: in P\n  source: { ref: nope }", "unknown reference key"),
    ("- params: { L: EL, Q: CQ }\n  claim: in P\n  extra: 1", "unknown fields"),
])
def test_result_validation(make_data, results, msg):
    with pytest.raises(DataError) as e:
        load(make_data({"omq": omq(results)}))
    assert msg in str(e.value)
    assert "result #1" in str(e.value)


def test_problem_validation(make_data):
    bad = omq("[]").replace("kind: logic", "kind: nope")
    with pytest.raises(DataError, match="unknown kind 'nope'"):
        load(make_data({"omq": bad}))
    with pytest.raises(DataError, match="must equal the file name"):
        load(make_data({"other": omq("[]")}))
    bad = omq("[]").replace("direction: monotone", "direction: up", 1)
    with pytest.raises(DataError, match="direction"):
        load(make_data({"omq": bad}))


def test_order_validation(make_data):
    with pytest.raises(DataError, match="cycle"):
        load(make_data({}, logics="elements: [a, b]\ninclusions: [[a, b, a]]\n"))


def test_values_subset_sorted(make_data):
    db = load(make_data({"omq": omq("[]").replace(
        "kind: query_language,", "kind: query_language, values: [UCQ, AQ],")}))
    assert db.problems[0].parameters[1].values == ["AQ", "UCQ"]


def test_element_syntax(make_data):
    logics = """
    syntax_note: "$A$ is a concept name."
    elements:
      - id: a
        syntax:
          - Concepts: '$C ::= A$'
          - Concept inclusions: '$C \\sqsubseteq D$'
      - b
    inclusions: [[a, b]]
    """
    db = load(make_data({}, logics=logics))
    order = db.orders["logic"]
    assert order.syntax_note == "$A$ is a concept name."
    assert order.elements["a"].syntax == [("Concepts", "$C ::= A$"),
                                          ("Concept inclusions", "$C \\sqsubseteq D$")]
    assert order.elements["b"].syntax == []
    bad = "elements:\n  - id: a\n    syntax: [{x: 1, y: 2}]\n"
    with pytest.raises(DataError, match="single 'heading: rule' pair"):
        load(make_data({}, logics=bad))
