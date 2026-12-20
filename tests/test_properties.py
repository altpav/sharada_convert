import unicodedata as u

from hypothesis import given, settings, strategies as st

from sharada_convert import convert
from sharada_convert import _data as D

ALPHABET = sorted({chr(c) for c in range(0x11180, 0x111E0)} |
                  {chr(c) for c in range(0x11B60, 0x11B68)} | {" ", "a", "\u200d"})
OM_SEQ = D.OM_SHARADA_SEQUENCE


@settings(max_examples=3000, deadline=None)
@given(st.text(alphabet=ALPHABET, max_size=24))
def test_any_sharada_string_survives_devanagari_round_trip(s):
    expected = u.normalize("NFC", s.replace(chr(0x111C4), OM_SEQ))
    dev = convert(s, "sharada", "devanagari")
    assert convert(dev, "devanagari", "sharada") == expected


@settings(max_examples=1500, deadline=None)
@given(st.text(alphabet=ALPHABET, max_size=24))
def test_conversion_output_is_always_nfc_and_never_raises(s):
    for dst in ("devanagari", "iast"):
        out = convert(s, "sharada", dst)
        assert out == u.normalize("NFC", out)
