import pytest

from dlresults.claims import ClaimError, bound_text, parse_claim
from dlresults.orders import ComplexityOrder, Element

C = ComplexityOrder("complexity_class", "C", [Element("P", aliases=["PTime"]), Element("coNP")],
                    [("P", "coNP")])


@pytest.mark.parametrize("text, norm, bounds", [
    ("in P", "in P", [("upper", "P")]),
    ("in PTime", "in P", [("upper", "P")]),
    ("coNP-hard", "coNP-hard", [("lower", "coNP")]),
    ("coNP-complete", "coNP-complete", [("lower", "coNP"), ("upper", "coNP")]),
    ("trivial", "trivial", [("upper", "trivial")]),
    ("in decidable", "decidable", [("upper", "decidable")]),
    ("undecidable", "undecidable", [("lower", "undecidable")]),
    ("  in   P ", "in P", [("upper", "P")]),
])
def test_parse(text, norm, bounds):
    assert parse_claim(text, C) == (norm, bounds)


@pytest.mark.parametrize("text", ["trivial-hard", "decidable-complete", "in undecidable",
                                  "NP-hard", "P", "hard for P", ""])
def test_invalid(text):
    with pytest.raises(ClaimError):
        parse_claim(text, C)


def test_bound_text():
    assert bound_text("upper", "P") == "in P"
    assert bound_text("lower", "P") == "P-hard"
    assert bound_text("lower", "undecidable") == "undecidable"
    assert bound_text("upper", "trivial") == "trivial"
