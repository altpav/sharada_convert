import random
import unicodedata as u

from hypothesis import given, settings, strategies as st

from sharada_convert import convert
from sharada_convert.roman import SCHEMES

CONS = list("कखगघङचछजझञटठडढणतथदधनपफबभमयरलळवशषसह")
INDEP = list("अआइईउऊऋॠऌॡएऐओऔ")
SIGNS = list("ािीुूृॄॢॣेैोौ")
KSIGNS = list("\u093A\u093B\u0956\u0957\u0946\u094A\u0945\u0949")
MARKS = list("ंःँ")
DEV_ALPHABET = CONS + INDEP + SIGNS + ["्"] + MARKS + list("ऽ।॥ 1-")


@st.composite
def well_formed_devanagari(draw):
    """Grammar-based: syllables, independent vowels, marks, punctuation, spaces."""
    out = []
    for _ in range(draw(st.integers(0, 6))):
        kind = draw(st.sampled_from(["syl", "syl", "syl", "indep", "punct"]))
        if kind == "syl":
            for _ in range(draw(st.integers(0, 2))):          # conjunct members
                out.append(draw(st.sampled_from(CONS)))
                if draw(st.booleans()):
                    out.append("\u093C")
                out.append("्")
            out.append(draw(st.sampled_from(CONS)))
            if draw(st.integers(0, 5)) == 0:
                out.append("\u093C")
            out.append(draw(st.sampled_from(["", "", "्"] + SIGNS + KSIGNS)))
        elif kind == "indep":
            out.append(draw(st.sampled_from(INDEP)))
        else:
            out.append(draw(st.sampled_from(list("ऽ।॥ 1-"))))
        if kind != "punct" and draw(st.integers(0, 4)) == 0:
            out.append(draw(st.sampled_from(MARKS)))
    return "".join(out)


@settings(max_examples=4000, deadline=None)
@given(well_formed_devanagari(), st.sampled_from(["iast", "hk", "itrans"]))
def test_well_formed_devanagari_survives_a_roman_round_trip(s, scheme):
    r = convert(s, "devanagari", scheme)
    back = convert(r, scheme, "devanagari")
    assert back == u.normalize("NFC", s), (s, r, back)


@settings(max_examples=2000, deadline=None)
@given(st.text(alphabet=DEV_ALPHABET, max_size=20), st.sampled_from(["iast", "hk", "itrans"]))
def test_malformed_devanagari_never_crashes_and_is_deterministic(s, scheme):
    # Stray viramas/marks have no Roman spelling; no round-trip promise, but no crash.
    assert convert(s, "devanagari", scheme) == convert(s, "devanagari", scheme)


@settings(max_examples=2500, deadline=None)
@given(st.text(max_size=40), st.sampled_from(["iast", "hk", "itrans"]))
def test_parser_never_crashes_on_arbitrary_text_and_is_deterministic(s, scheme):
    a = convert(s, scheme, "sharada")
    assert a == convert(s, scheme, "sharada")


@settings(max_examples=1500, deadline=None)
@given(st.lists(st.sampled_from(sorted({t for sc in SCHEMES.values() for t in sc.tokens} | {"·", "_", "{}", " ", "'"})),
                max_size=14))
def test_token_soup_never_crashes_and_is_idempotent_through_devanagari(parts):
    for scheme in ("iast", "hk", "itrans"):
        s = "".join(parts)
        dev = convert(s, scheme, "devanagari")
        # whatever we produced must itself be stable when converted onward and back
        again = convert(convert(dev, "devanagari", scheme), scheme, "devanagari")
        assert again == dev, (scheme, s, dev, again)
