"""Differential tests of the Roman layer against two independent libraries.
Skipped when they are not installed."""
import collections
import random
import unicodedata as u

import pytest

sanscript = pytest.importorskip("indic_transliteration.sanscript")
akshara = pytest.importorskip("aksharamukha.transliterate")

from sharada_convert import convert
from sharada_convert.roman import SCHEMES
from corpus import syllables, conjuncts

NFC = lambda s: u.normalize("NFC", s)
KS = "\u093a\u093b\u0956\u0957\u0946\u094a\u0945\u0949\u0973\u090e\u0912"
LIB = {"iast": (sanscript.IAST, "IAST"), "hk": (sanscript.HK, "HK"), "itrans": (sanscript.ITRANS, "ITRANS")}


def corpus():
    dev = [convert(s, "sharada", "devanagari") for s in syllables() + conjuncts()]
    return [d for d in dev if "\u093c" not in d and not any(c in d for c in KS)
            and not any(c in d for c in "ऩऱऴ")]


def strip_sep(s):
    return s.replace("\u00b7", "").replace("_", "").replace("{}", "").replace("`", "")


def test_hk_output_equals_indic_transliteration_exactly_up_to_separators():
    dev = corpus()
    for d in dev:
        assert strip_sep(convert(d, "devanagari", "hk")) == strip_sep(
            sanscript.transliterate(d, sanscript.DEVANAGARI, sanscript.HK)), d


def test_iast_output_differs_from_indic_transliteration_only_in_named_conventions():
    for d in corpus():
        ours = strip_sep(convert(d, "devanagari", "iast")).replace("m\u0310", "~")
        theirs = sanscript.transliterate(d, sanscript.DEVANAGARI, sanscript.IAST)
        if d == "ॐ":
            continue  # we write the explicit tag {om}; they write oṃ (lossy)
        assert ours == theirs, d


@pytest.mark.parametrize("scheme", ["iast", "hk", "itrans"])
@pytest.mark.parametrize("tool", ["indic", "akshara"])
def test_our_parser_reads_other_tools_output_except_where_that_tool_is_lossy(scheme, tool):
    dev = corpus()
    ls, an = LIB[scheme]
    if tool == "indic":
        out = [sanscript.transliterate(d, sanscript.DEVANAGARI, ls) for d in dev]
    else:
        out = akshara.process("Devanagari", an, "\n".join(dev)).split("\n")
    groups = collections.defaultdict(set)
    for d, o in zip(dev, out):
        groups[o].add(d)
    for d, o in zip(dev, out):
        if len(groups[o]) > 1:
            continue                      # the other tool maps two inputs to one string
        back = convert(o, scheme, "devanagari")
        if NFC(back) == NFC(d):
            continue
        # documented convention conflicts: for ITRANS these tools write च्ह / श्ह / ळ्ळि as
        # chha / shha / LLi, which the ITRANS specification itself reads as छ / ष / ऌ
        assert scheme == "itrans" and d.startswith(("च्ह", "श्ह", "ळ्ळि")), (tool, d, o, back)


@pytest.mark.parametrize("scheme", ["iast", "hk", "itrans"])
def test_random_roman_words_parse_like_the_reference_tools(scheme):
    random.seed(11)
    ls, an = LIB[scheme]
    sc = SCHEMES[scheme]
    cons, vow = list(sc.cons.values()), list(sc.vowels.values())
    words = []
    for _ in range(3000):
        w = ""
        for _ in range(random.randint(1, 4)):
            if random.random() < 0.25:
                w += random.choice(cons)
            w += random.choice(cons) + random.choice(vow)
            if random.random() < 0.15:
                w += random.choice([sc.marks["ं"], sc.marks["ः"]])
        words.append(w)
    ours = [convert(w, scheme, "devanagari") for w in words]
    ind = [sanscript.transliterate(w, ls, sanscript.DEVANAGARI) for w in words]
    aks = akshara.process(an, "Devanagari", "\n".join(words)).split("\n")
    bad_ind = [(w, o, x) for w, o, x in zip(words, ours, ind) if NFC(o) != NFC(x)]
    bad_aks = [(w, o, x) for w, o, x in zip(words, ours, aks) if NFC(o) != NFC(x.replace("\u200c", ""))]
    # allowed, named differences: HK 'zh' is read as one letter by indic-transliteration only;
    # Aksharamukha reads IAST ḻ as ऴ (Tamil zha) where we read ळ
    assert all("zh" in w for w, _, _ in bad_ind), bad_ind[:3]
    assert all("ḻ" in w for w, _, _ in bad_aks), bad_aks[:3]
