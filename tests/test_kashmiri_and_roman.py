"""Tests for Kashmiri orthography profiles, ISO 15919, readable mode, and audited bugs."""
import unicodedata as u

import pytest

from sharada_convert import (
    convert, convert_with_report, find_legacy_kashmiri_candidates,
    upgrade_legacy_kashmiri, UnmappedCharacterError,
)


def test_aw_094f_in_strict_and_kashmiri_2009_profiles():
    out_strict, warns_strict = convert_with_report("क\u094F", "devanagari", "sharada")
    assert out_strict == "𑆑\u094F"
    assert warns_strict and "2009 Kashmiri" in warns_strict[0][3]
    assert convert("क\u094F", "devanagari", "iast") == "k{aw}"
    assert convert("k{aw}", "iast", "devanagari") == "क\u094F"

    shr, warns_2009 = convert_with_report("क\u094F", "devanagari", "sharada", profile="kashmiri_2009")
    assert shr == "\U00011191\U00011B66" and not warns_2009
    assert convert(shr, "sharada", "devanagari", profile="kashmiri_2009") == "क\u094F"

    # When CANDRA E (0945) is also converted under kashmiri_2009, lossy collision is warned
    shr2, warns_col = convert_with_report("क\u094Fख\u0945", "devanagari", "sharada", profile="kashmiri_2009")
    assert shr2 == "\U00011191\U00011B66\U00011192\U00011B66"
    assert len(warns_col) == 1 and warns_col[0][0] == "lossy" and warns_col[0][1] == 3


def test_kashmiri_independent_vowels_profiles():
    pairs_2009 = [
        ("\u0973", "\U00011183\U00011B60"),  # ॳ OE
        ("\u0974", "\U00011183\U00011B61"),  # ॴ OOE
        ("\u0976", "\U00011183\U00011B62"),  # ॶ UE
        ("\u0977", "\U00011183\U00011B63"),  # ॷ UUE
        ("\u090E", "\U0001118D\U00011B64"),  # ऎ SHORT E
        ("\u0912", "\U0001118F\U00011B65"),  # ऒ SHORT O
        ("\u0975", "\U00011183\U00011B66"),  # ॵ AW (2009)
        ("\u090D", "\U0001118D\U00011B66"),  # ऍ CANDRA E
        ("\u0911", "\U00011183\U00011B67"),  # ऑ CANDRA O
    ]
    for dev, shr in pairs_2009:
        assert convert(dev, "devanagari", "sharada", profile="kashmiri_2009") == shr
        assert convert(shr, "sharada", "devanagari", profile="kashmiri_2009") == dev

    # 2002 profile maps ॲ (0972) <-> A + CANDRA E instead of ॵ (0975)
    assert convert("\u0972", "devanagari", "sharada", profile="kashmiri_2002") == "\U00011183\U00011B66"
    assert convert("\U00011183\U00011B66", "sharada", "devanagari", profile="kashmiri_2002") == "\u0972"


def test_prishthamatra_single_and_compound_vowels_in_roman():
    for src in ("क\u094E", "क\u094E\u093E", "क\u094E\u0947", "क\u094E\u094B"):
        for sch in ("iast", "iso15919", "hk", "itrans"):
            r = convert(src, "devanagari", sch)
            assert "\u094E" not in r and not r.startswith("ka")
            assert convert(r, sch, "devanagari") == src


def test_non_nfc_virama_nukta_roman_roundtrip_does_not_drop_virama():
    non_nfc = "क\u094D\u093Cअ"
    for sch in ("iast", "iso15919", "hk", "itrans"):
        r = convert(non_nfc, "devanagari", sch)
        assert convert(r, sch, "devanagari") == "क़्अ", (sch, r)


def test_strict_and_report_apply_to_roman_output_and_preserve_indices():
    with pytest.raises(UnmappedCharacterError):
        convert("\U00011B00", "devanagari", "iast", strict=True)
    with pytest.raises(UnmappedCharacterError):
        convert("क\u1CF2", "devanagari", "iast", strict=True)
    with pytest.raises(UnmappedCharacterError):
        convert("\U00011191\U000111CB", "sharada", "iast", strict=True)

    out, warns = convert_with_report("\U0001118F\U00011180", "sharada", "devanagari", om_sequence_is_om=False)
    assert out == "ओँ" and not warns

    # Caller input index preserved despite precomposed nukta expansion (U+0958 is 1 char)
    out_w, warns_w = convert_with_report("\u0958\u0976", "devanagari", "sharada")
    assert out_w == "𑆑𑇊\u0976" and warns_w[0][1] == 1

    # Char offset preserved in devanagari_to_roman warnings and ISO kashmiri_2009 round-trip
    out_r, warns_r = convert_with_report("क\u1CF2", "devanagari", "iast")
    assert out_r == "ka\u1CF2" and warns_r[0][1] == 1
    assert convert("k\u014F", "iso15919", "sharada", profile="kashmiri_2009") == "\U00011191\U00011B66"
    assert convert("\U00011191\U00011B66", "sharada", "iso15919", profile="kashmiri_2009") == "k\u014F"


def test_devanagari_extended_a_and_vedic_neutral_categories():
    # Devanagari Extended-A is flagged, not silently passed
    _, w1 = convert_with_report("\U00011B00", "devanagari", "sharada")
    assert len(w1) == 1
    # Combining Kashmiri Rigvedic svarita (Mn) is neutral
    out_mn, w_mn = convert_with_report("अ\u1CE0", "devanagari", "sharada")
    assert out_mn == "\U00011183\u1CE0" and not w_mn
    # Spacing Vedic ARDHAVISARGA (Lo) is flagged, not silently neutral
    _, w_lo = convert_with_report("क\u1CF2", "devanagari", "sharada")
    assert len(w_lo) == 1


def test_legacy_candidates_with_nukta_and_opt_in_upgrade():
    nukta_legacy = "\U00011196\U000111CA\U000111CB"
    assert find_legacy_kashmiri_candidates(nukta_legacy) == [(0, nukta_legacy)]
    upgraded, changes = upgrade_legacy_kashmiri(
        "\U00011191\U000111CB \U00011191\U000111B3\U000111CB " + nukta_legacy
    )
    assert upgraded == "\U00011191\U00011B60 \U00011191\U00011B61 \U00011196\U000111CA\U00011B60"
    assert len(changes) == 3


def test_sha_nukta_as_zha_opt_in():
    assert convert("\U000111AF\U000111CA", "sharada", "devanagari") == "श़"
    assert convert("\U000111AF\U000111CA", "sharada", "devanagari", sha_nukta_as_zha=True) == "ॹ"
    assert convert("ॹ", "devanagari", "sharada", sha_nukta_as_zha=True) == "\U000111AF\U000111CA"


def test_iso15919_distinct_letters_and_nuktas():
    assert convert("ळ", "devanagari", "iso15919") == "ḷa"
    assert convert("ऴ", "devanagari", "iso15919") == "ḻa"
    assert convert("ऋ", "devanagari", "iso15919") == "r\u0325"
    assert convert("ड़", "devanagari", "iso15919") == "ṛa"
    assert convert("क़लम", "devanagari", "iso15919") == "qalama"
    assert convert("ख़बर", "devanagari", "iso15919") == "k\u035Fhabara"
    assert convert("ग़ज़ल", "devanagari", "iso15919") == "ġazala"
    assert convert("ड़्ह", "devanagari", "iso15919") == "ṛ·ha"
    for w in ("ळ", "ऴ", "ऋ", "ड़", "ढ़", "क़लम", "ख़बर", "ग़ज़ल", "ड़्ह", "च़्रार", "क\u093Bशुर", "ॳ", "ॴ", "ॶ", "ॷ", "ॵ", "ॲ", "आ\u093A"):
        r = convert(w, "devanagari", "iso15919")
        assert convert(r, "iso15919", "devanagari") == u.normalize("NFC", w), (w, r)


def test_readable_modes_hindi_kashmiri_sanskrit():
    assert convert("कमला राम इन्द्र प्रिय", "devanagari", "iast", mode="readable", reading_lang="hindi") == "kamlā rām indra priya"
    assert convert("क\u093Bशुर थ\u093Aन्य् च़्रार", "devanagari", "iso15919", mode="readable", reading_lang="kashmiri") == "kạ̄śur thạnʲ tsrār"
    assert convert("क\u094E क\u094E\u0947 क\u094E\u093E क\u094E\u094B", "devanagari", "iast", mode="readable") == "ke kai ko kau"


def test_digits_zwj_avagraha_and_itrans_aliases():
    assert convert("१२३", "devanagari", "iast") == "{1}{2}{3}"
    assert convert("१२३", "devanagari", "iast", digits="ascii") == "123"
    assert convert("123", "iast", "devanagari", digits="native") == "१२३"
    assert convert("x 1 ?", "iast", "devanagari") == "x 1 ?"

    zwj_txt = "क्\u200dष"
    r_zwj = convert(zwj_txt, "devanagari", "iast")
    assert r_zwj == "k{zwj}ṣa" and convert(r_zwj, "iast", "devanagari") == zwj_txt

    assert convert("don't", "iast", "sharada", avagraha_style="typographic") == "𑆢𑆾𑆤𑇀'𑆠𑇀"
    assert convert("so\u2019ham", "iast", "devanagari", avagraha_style="typographic") == "सोऽहम्"

    assert convert("k.h", "itrans", "devanagari") == "क्"
    assert convert("AUM", "itrans", "devanagari") == "ॐ"
    assert convert("xa", "itrans", "devanagari") == "क्ष"
    assert convert("JNaana", "itrans", "devanagari") == "ज्ञान"
    assert convert("gaN^gaa", "itrans", "devanagari") == "गङ्गा"
