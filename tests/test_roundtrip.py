import unicodedata as u

import pytest

from sharada_convert import convert
from sharada_convert import _data as D
from corpus import syllables, conjuncts, triple_conjuncts

NFC = lambda s: u.normalize("NFC", s)


@pytest.mark.parametrize("batch", [syllables, conjuncts, triple_conjuncts])
def test_sharada_devanagari_sharada_is_identity(batch):
    for s in batch():
        dev = convert(s, "sharada", "devanagari")
        assert convert(dev, "devanagari", "sharada") == NFC(s), s


SCHEMES4 = ["iast", "iso15919", "hk", "itrans"]


@pytest.mark.parametrize("scheme", SCHEMES4)
@pytest.mark.parametrize("batch", [syllables, conjuncts, triple_conjuncts])
def test_sharada_roman_sharada_is_identity(batch, scheme):
    for s in batch():
        r = convert(s, "sharada", scheme)
        assert convert(r, scheme, "sharada") == NFC(s), (s, r)


@pytest.mark.parametrize("scheme", SCHEMES4)
@pytest.mark.parametrize("batch", [syllables, conjuncts])
def test_devanagari_roman_devanagari_is_identity(batch, scheme):
    for s in batch():
        dev = convert(s, "sharada", "devanagari")
        r = convert(dev, "devanagari", scheme)
        assert convert(r, scheme, "devanagari") == dev, (dev, r)


@pytest.mark.parametrize("scheme", SCHEMES4)
def test_roman_output_is_pure_text_for_the_whole_standard_repertoire(scheme):
    # No Devanagari or Sharada characters leak into any Roman scheme output,
    # including digits, marks, Prishthamatra E compounds, nuktas, and ZHA.
    extra = [
        "१२३४५६७८९०", "क\u094E", "क\u094E\u093E", "क\u094E\u0947", "क\u094E\u094B",
        "क\u094F", "क\u0955", "क\uA8FF", "क\u0900", "क\u0970", "क\uA8FB", "क\uA8FC",
        "ॹ", "ॹा", "ॹ्", "ॴ", "ॵ", "ॶ", "ॷ", "ॲ", "ऍ", "ऑ",
    ]
    shr_extra = [
        "".join(chr(0x111D0 + i) for i in range(10)),
        "\U00011191\U000111CE", "\U00011191\U000111CE\U000111B3",
        "\U00011191\U000111CF", "\U000111C7", "\U000111DB", "\U000111DC",
    ]
    for s in syllables() + shr_extra:
        r = convert(s, "sharada", scheme)
        assert all(not (0x0900 <= ord(c) <= 0x097F or 0xA8E0 <= ord(c) <= 0xA8FF or 0x11180 <= ord(c) <= 0x11B7F)
                   for c in r), (scheme, s, r)
    for d in extra:
        r = convert(d, "devanagari", scheme)
        assert all(not (0x0900 <= ord(c) <= 0x097F or 0xA8E0 <= ord(c) <= 0xA8FF or 0x11180 <= ord(c) <= 0x11B7F)
                   for c in r), (scheme, d, r)
        assert convert(r, scheme, "devanagari") == NFC(d), (scheme, d, r)


def test_hk_and_itrans_output_are_pure_ascii():
    for s in syllables():
        for scheme in ("hk", "itrans"):
            r = convert(s, "sharada", scheme)
            assert r.isascii(), (scheme, s, r)
