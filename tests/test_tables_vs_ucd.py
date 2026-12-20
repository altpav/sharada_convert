"""Independent verification of the hand-written tables against the UCD
(Python's unicodedata, UCD 15.0) and the Unicode 18.0 Sharada Supplement chart."""
import re
import unicodedata as u

from sharada_convert import _data as D


def strip(name):
    return re.sub(r"^(SHARADA|DEVANAGARI|VEDIC) ", "", name)


ALLOWED_CATEGORY_DIFFS = {
    (0x094B, 0x111BE),  # DEVANAGARI sign O is Mc, SHARADA sign O is Mn (UCD fact)
    (0x094D, 0x111C0),  # virama: Mn in Devanagari, Mc in Sharada (UCD fact)
}
PROPOSAL_CATEGORIES = {  # L2/23-122 character properties
    0x11B60: "Mn", 0x11B61: "Mc", 0x11B62: "Mn", 0x11B63: "Mn",
    0x11B64: "Mn", 0x11B65: "Mc", 0x11B66: "Mn", 0x11B67: "Mc",
}


def test_pairs_are_a_bijection():
    devs = [d for d, _ in D.DEV2SHR_PAIRS]
    shrs = [s for _, s in D.DEV2SHR_PAIRS]
    assert len(set(devs)) == len(devs)
    assert len(set(shrs)) == len(shrs)


def test_every_non_supplement_pair_has_matching_unicode_names():
    for d, s in D.DEV2SHR_PAIRS:
        if s >= 0x11B60:
            continue
        assert strip(u.name(chr(d))) == strip(u.name(chr(s))), (hex(d), hex(s))


def test_categories_match_except_documented_ucd_differences():
    for d, s in D.DEV2SHR_PAIRS:
        if s >= 0x11B60 or (d, s) in ALLOWED_CATEGORY_DIFFS:
            continue
        assert u.category(chr(d)) == u.category(chr(s)), (hex(d), hex(s))


def test_supplement_pairs_match_chart_names_and_proposal_categories():
    for d, s in D.KASHMIRI_VOWEL_SIGNS:
        assert strip(u.name(chr(d))) == strip(D.KASHMIRI_SIGN_NAMES[s])
        assert u.category(chr(d)) == PROPOSAL_CATEGORIES[s]


def test_supplement_cross_references_equal_the_18_0_chart():
    chart = {0x11B60: 0x093A, 0x11B61: 0x093B, 0x11B62: 0x0956, 0x11B63: 0x0957,
             0x11B64: 0x0946, 0x11B65: 0x094A, 0x11B66: 0x0945, 0x11B67: 0x0949}
    assert {s: d for d, s in D.KASHMIRI_VOWEL_SIGNS} == chart


def test_all_96_assigned_sharada_characters_are_accounted_for_exactly_once():
    assigned = {c for c in range(0x11180, 0x111E0) if u.category(chr(c)) != "Cn"}
    assert len(assigned) == 96
    mapped = {s for _, s in D.DEV2SHR_PAIRS if s < 0x11B60}
    special = {D.OM_SHARADA_DISCOURAGED}
    none = set(D.SHARADA_WITHOUT_DEVANAGARI)
    assert mapped | special | none == assigned
    assert not (mapped & special) and not (mapped & none) and not (special & none)


def test_nukta_decompositions_agree_with_unicode():
    for pre, base in D.NUKTA_DECOMPOSITIONS.items():
        assert u.decomposition(chr(pre)) == f"{base:04X} 093C"


def test_combining_classes_assumed_by_nfc_reordering():
    assert u.combining(chr(0x111CA)) == 7 and u.combining(chr(0x111C0)) == 9
    assert u.combining(chr(0x093C)) == 7 and u.combining(chr(0x094D)) == 9


def test_kashmiri_independent_letters_are_the_documented_devanagari_ones():
    assert u.name(chr(0x090E)) == "DEVANAGARI LETTER SHORT E"
    assert u.name(chr(0x0912)) == "DEVANAGARI LETTER SHORT O"
    assert u.name(chr(0x0973)) == "DEVANAGARI LETTER OE"
    assert u.name(chr(0x094F)) == "DEVANAGARI VOWEL SIGN AW"


def test_vedic_neutral_only_includes_combining_marks_and_dev_ext_a_is_in_range():
    for cp in D.VEDIC_NEUTRAL:
        assert u.category(chr(cp)) == "Mn", hex(cp)
    assert any(lo <= 0x11B00 <= hi for lo, hi in D.DEVANAGARI_RANGES)
