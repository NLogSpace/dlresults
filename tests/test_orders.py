import pytest

from dlresults.orders import ComplexityOrder, Element, Order, OrderError


def order(names, chains):
    incl = [(a, b) for c in chains for a, b in zip(c, c[1:])]
    return Order("o", "O", [Element(n) for n in names], incl)


def test_closure_is_reflexive_and_transitive():
    o = order("abc", [["a", "b", "c"]])
    assert o.leq("a", "a") and o.leq("a", "c")
    assert not o.leq("c", "a")
    assert o.lt("a", "b") and not o.lt("a", "a")


def test_cycle_is_an_error():
    with pytest.raises(OrderError, match="cycle"):
        order("ab", [["a", "b", "a"]])


def test_unknown_element_and_duplicate_alias():
    with pytest.raises(OrderError, match="unknown"):
        order("ab", [["a", "x"]])
    with pytest.raises(OrderError, match="duplicate"):
        Order("o", "O", [Element("a", aliases=["b"]), Element("b")], [])


def test_aliases_resolve():
    o = Order("o", "O", [Element("PSpace", aliases=["PSPACE"])], [])
    assert o.resolve("PSPACE") == "PSpace"


def test_linear_extension_respects_order_and_declaration():
    o = order(["top", "x", "y", "bot"], [["bot", "x", "top"], ["bot", "y", "top"]])
    assert o.linear_extension() == ["bot", "x", "y", "top"]
    assert o.linear_extension(["top", "y"]) == ["y", "top"]


def test_covers_and_extrema():
    o = order("abcd", [["a", "b", "d"], ["a", "c", "d"]])
    assert set(o.covers()) == {("a", "b"), ("a", "c"), ("b", "d"), ("c", "d")}
    assert o.minima(["b", "c", "d"]) == ["b", "c"]
    assert o.maxima(["a", "b", "c"]) == ["b", "c"]


def test_complexity_order_reserved_elements_and_separations():
    c = ComplexityOrder("complexity_class", "C", [Element("P"), Element("ExpTime")],
                        [("P", "ExpTime")], separations=[("P", "ExpTime")])
    assert c.leq("trivial", "P") and c.leq("ExpTime", "decidable")
    assert c.known_not_leq("ExpTime", "P") == ("P", "ExpTime")
    assert c.known_not_leq("P", "ExpTime") is None
    with pytest.raises(OrderError, match="separation"):
        ComplexityOrder("complexity_class", "C", [Element("P"), Element("NP")], [],
                        separations=[("P", "NP")])


def test_complexity_order_tight_upper_bounds():
    c = ComplexityOrder("complexity_class", "C", [Element("AC0", aliases=["AC^0"]), Element("P")],
                        [("AC0", "P")], tight_upper_bounds=["AC^0"])
    assert c.tight_upper_bounds == {"AC0"}
    with pytest.raises(OrderError, match="tight_upper_bounds"):
        ComplexityOrder("complexity_class", "C", [Element("P")], [], tight_upper_bounds=["trivial"])
