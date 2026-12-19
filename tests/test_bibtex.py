from dlresults.bibtex import clean, parse

BIB = r"""
% a comment
@inproceedings{a2005,
  author    = {Franz Baader and Sebastian Brandt and Carsten Lutz},
  title     = {Pushing the {EL} Envelope},
  booktitle = "Proc. of IJCAI",
  pages     = {364--369},
  year      = 2005,
  doi       = {10.1000/xyz},
}
@string{foo = "bar"}
@article{b1991, author = {Schmidt-Schau{\ss}, Manfred and Smolka, Gert}, title = {T}, journal = {AI}, volume = 48, number = {1}, year = {1991}}
"""


def test_parse_and_format():
    e = parse(BIB)
    assert set(e) == {"a2005", "b1991"}
    a = e["a2005"]
    assert a.get("title") == "Pushing the EL Envelope"
    assert a.short == "Baader et al. 2005"
    assert a.url == "https://doi.org/10.1000/xyz"
    assert "364–369" in a.html()
    b = e["b1991"]
    assert b.authors == ["Manfred Schmidt-Schauß", "Gert Smolka"]
    assert b.short == "Schmidt-Schauß & Smolka 1991"
    assert "<i>AI</i> 48(1)" in b.html()


def test_clean_accents():
    assert clean(r"Mantas {\v{S}}imkus") == "Mantas Šimkus"
    assert clean(r"G{\"o}del and Erd\H{o}s") .startswith("Gödel")
    assert clean(r"Fran\c{c}ois") == "François"
