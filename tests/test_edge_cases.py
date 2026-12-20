import unicodedata as u

import pytest

from sharada_convert import (convert, convert_with_report, UnmappedCharacterError,
                             find_legacy_kashmiri_candidates)

C = chr


def d2s(t, **k): return convert(t, "devanagari", "sharada", **k)
def s2d(t, **k): return convert(t, "sharada", "devanagari", **k)


def test_vinayak_reference_word():
    assert d2s("विनायक") == "𑆮𑆴𑆤𑆳𑆪𑆑"
    assert convert("vināyaka", "iast", "sharada") == "𑆮𑆴𑆤𑆳𑆪𑆑"
    assert s2d("𑆮𑆴𑆤𑆳𑆪𑆑") == "विनायक"


def test_conjuncts_are_virama_sequences():
    assert d2s("क्ष") == C(0x11191) + C(0x111C0) + C(0x111B0)
    assert d2s("ज्ञ") == C(0x11198) + C(0x111C0) + C(0x1119A)


def test_om_both_directions():
    assert d2s("ॐ") == C(0x1118F) + C(0x11180)          # chart's recommended sequence
    assert s2d(C(0x111C4)) == "ॐ"                        # discouraged character still readable
    assert s2d(C(0x1118F) + C(0x11180)) == "ॐ"           # the recommended sequence IS om
    assert s2d(C(0x1118F) + C(0x11180), om_sequence_is_om=False) == "ओँ"
    assert d2s(s2d(C(0x1118F) + C(0x11180))) == C(0x1118F) + C(0x11180)


@pytest.mark.parametrize("src", ["क\u093C", "\u0958", "ऩ", "\u0931", "\u0934"])
def test_nukta_in_precomposed_and_decomposed_forms(src):
    out = d2s(src)
    assert C(0x111CA) in out and len(out) == 2
    assert s2d(out) == u.normalize("NFC", u.normalize("NFD", src))


def test_all_eight_new_kashmiri_signs_each_direction():
    pairs = [(0x093A, 0x11B60), (0x093B, 0x11B61), (0x0956, 0x11B62), (0x0957, 0x11B63),
             (0x0946, 0x11B64), (0x094A, 0x11B65), (0x0945, 0x11B66), (0x0949, 0x11B67)]
    for dv, sh in pairs:
        assert d2s("क" + C(dv)) == C(0x11191) + C(sh)
        assert s2d(C(0x11191) + C(sh)) == "क" + C(dv)


def test_new_signs_are_never_replaced_by_legacy_workarounds():
    out = d2s("क\u093A")
    assert C(0x111CB) not in out and C(0x111CC) not in out


def test_kashmiri_independent_letters_with_settled_spelling():
    assert d2s("\u090E") == C(0x1118D) + C(0x11B64)
    assert d2s("\u0912") == C(0x1118F) + C(0x11B65)
    assert d2s("\u0973") == C(0x11183) + C(0x11B60)
    assert s2d(C(0x11183) + C(0x11B60)) == "\u0973"


@pytest.mark.parametrize("cp", [0x0972, 0x0974, 0x0975, 0x0976, 0x0977, 0x090D, 0x0911])
def test_unresolved_independent_letters_are_preserved_and_reported(cp):
    out, warns = convert_with_report(C(cp), "devanagari", "sharada")
    assert out == C(cp) and warns and warns[0][0] == "unmapped"
    with pytest.raises(UnmappedCharacterError):
        d2s(C(cp), strict=True)


@pytest.mark.parametrize("cp", [0x111C8, 0x111C9, 0x111CB, 0x111CC, 0x111CD,
                                0x111DA, 0x111DD, 0x111DE, 0x111DF])
def test_sharada_only_characters_are_preserved_and_reported(cp):
    out, warns = convert_with_report(C(cp), "sharada", "devanagari")
    assert out == C(cp) and len(warns) == 1
    assert s2d(C(0x11191) + C(cp)) == "क" + C(cp)
    with pytest.raises(UnmappedCharacterError):
        s2d(C(cp), strict=True)


def test_unassigned_supplement_code_points_are_preserved_not_invented():
    for cp in range(0x11B68, 0x11B80):
        assert s2d(C(cp)) == C(cp)
        assert d2s(C(cp)) == C(cp)


def test_joiners_ascii_empty_and_astral_pass_through():
    assert d2s("क्\u200dष") == C(0x11191) + C(0x111C0) + "\u200d" + C(0x111B0)
    assert d2s("") == "" and s2d("") == ""
    assert d2s("abc 123 \U0001F600") == "abc 123 \U0001F600"
    assert d2s("abc विनायक def") == "abc 𑆮𑆴𑆤𑆳𑆪𑆑 def"


def test_punctuation_digits_and_signs():
    assert d2s("॥ १२३ ।") == C(0x111C6) + " " + "".join(map(C, (0x111D1, 0x111D2, 0x111D3))) + " " + C(0x111C5)
    assert d2s("ऽ") == C(0x111C1)
    assert d2s("\u1CF5\u1CF6") == C(0x111C2) + C(0x111C3)
    assert d2s("\u0950") != C(0x111C4)  # never emit the discouraged OM


def test_vedic_accent_marks_are_neutral():
    out, warns = convert_with_report("अ\u0951", "devanagari", "sharada")
    assert out == C(0x11183) + "\u0951" and not warns


def test_nfc_reorders_virama_and_nukta_canonically():
    s = C(0x11191) + C(0x111C0) + C(0x111CA)      # non-canonical order
    assert s2d(s) == u.normalize("NFC", "क\u094D\u093C")
    assert d2s("क\u094D\u093C") == u.normalize("NFC", s)


def test_wrong_types_and_schemes():
    with pytest.raises(TypeError):
        convert(b"abc", "iast", "sharada")
    with pytest.raises(ValueError):
        convert("a", "iast", "klingon")
    assert convert("विनायक", "devanagari", "devanagari") == "विनायक"


def test_idempotent_on_already_converted_text():
    s = d2s("विनायक")
    assert d2s(s) == s and s2d(s2d(s)) == s2d(s)


def test_never_outputs_unassigned_sharada_code_points():
    import sharada_convert._data as D
    allowed = {s for _, s in D.DEV2SHR_PAIRS} | {0x1118F, 0x11180}
    for d, _ in D.DEV2SHR_PAIRS:
        for ch in d2s(C(d)):
            assert ord(ch) in allowed


# ---- Roman layer -----------------------------------------------------------
def r2d(t): return convert(t, "iast", "devanagari")
def d2r(t): return convert(t, "devanagari", "iast")


def test_casual_roman_is_NOT_solved_by_this_layer():
    # Documented limitation: casual spelling lacks information (vowel length,
    # final -a). This layer is exact only for IAST; casual input needs the
    # separate suggestion model.
    assert r2d("vinayak") == "विनयक्"
    assert r2d("vinayak") != "विनायक"


@pytest.mark.parametrize("dev,iast", [
    ("क्ह", "k·ha"), ("ख", "kha"), ("ट्ह", "ṭ·ha"), ("थ", "tha"),
    ("कइ", "ka·i"), ("कै", "kai"), ("अइ", "a·i"), ("ऐ", "ai"),
    ("क्इ", "k·i"), ("कउ", "ka·u"), ("कौ", "kau"), ("क्अ", "k·a"),
])
def test_hiatus_marker_disambiguates_digraphs(dev, iast):
    assert d2r(dev) == iast
    assert r2d(iast) == dev


def test_capitals_and_nfd_input_accepted():
    assert r2d("Vināyaka") == "विनायक"
    assert r2d(u.normalize("NFD", "vināyaka")) == "विनायक"


def test_tags_nukta_marks_and_punctuation():
    assert r2d("k{oe}") == "क\u093A"
    assert d2r("क\u093A") == "k{oe}"
    assert r2d("a{oe}") == "\u0973" and d2r("\u0973") == "a{oe}"
    assert r2d("k\u093Cā") == "क\u093Cा"
    assert r2d("saṃskṛtam|") == "संस्कृतम्।"
    assert r2d("o'") == "ओऽ"


def test_unknown_characters_survive_roman_conversion():
    assert r2d("x 1 ?") == "x 1 ?"


# ---- legacy detection --------------------------------------------------------
def test_legacy_candidates_are_reported_but_never_rewritten():
    legacy = C(0x11191) + C(0x111CB)
    assert find_legacy_kashmiri_candidates(legacy) == [(0, legacy)]
    assert find_legacy_kashmiri_candidates(C(0x11191) + C(0x11B60)) == []
    assert convert(legacy, "sharada", "sharada") == legacy


# ---- Harvard-Kyoto and ITRANS (ASCII-typable exact schemes) -----------------
GOLD = {  # hand-checked against the schemes' published conventions
    "hk": {"saMskRtam": "संस्कृतम्", "kRSNa": "कृष्ण", "zrIgaNezAya": "श्रीगणेशाय",
           "vinAyaka": "विनायक", "kAzmIra": "काश्मीर", "jJAna": "ज्ञान", "OM": "ॐ",
           "kaH": "कः", "ka~": "कँ", "a'": "अऽ"},
    "itrans": {"sa.nskRRitam": "संस्कृतम्", "kRRiShNa": "कृष्ण", "shrIgaNeshAya": "श्रीगणेशाय",
               "vinaayaka": "विनायक", "vinAyaka": "विनायक", "kaashmiira": "काश्मीर",
               "j~naana": "ज्ञान", "OM": "ॐ", "kaH": "कः", "ka.N": "कँ", "chhatra": "छत्र",
               "ch{}hatra": "च्हत्र"},
    "iast": {"saṃskṛtam": "संस्कृतम्", "kṛṣṇa": "कृष्ण", "śrīgaṇeśāya": "श्रीगणेशाय",
             "vināyaka": "विनायक", "kāśmīra": "काश्मीर", "jñāna": "ज्ञान",
             "ka~": "कँ", "kaṁ": "कं", "kal\u0324a": "कळ", "Śāradā": "शारदा"},
}


@pytest.mark.parametrize("scheme", ["hk", "itrans", "iast"])
def test_gold_words_per_scheme(scheme):
    for roman, dev in GOLD[scheme].items():
        assert convert(roman, scheme, "devanagari") == dev, (scheme, roman)
        assert convert(roman, scheme, "sharada") == convert(dev, "devanagari", "sharada")


def test_schemes_are_case_sensitive_where_the_scheme_says_so():
    assert convert("vinAyaka", "hk", "devanagari") == "विनायक"
    assert convert("vinayaka", "hk", "devanagari") == "विनयक"      # a != A
    assert convert("Vināyaka", "iast", "devanagari") == "विनायक"   # IAST ignores case


def test_ambiguous_sequences_get_scheme_specific_separators():
    assert convert("क्ह", "devanagari", "hk") == "k_ha"
    assert convert("क्ह", "devanagari", "itrans") == "k{}ha"
    assert convert("च्ह", "devanagari", "itrans") == "ch{}ha"      # not chha = छ
    assert convert("लृ", "devanagari", "hk") == "l`R"              # not lR = ऌ (` keeps ल and ृ together)
    assert convert("क्लृप्त", "devanagari", "hk") == "kl`Rpta"
    assert convert("श्ह", "devanagari", "itrans") == "sh{}ha"      # not shha
    for scheme in ("hk", "itrans", "iast"):
        for dev in ("क्ह", "कइ", "क्इ", "अइ", "च्ह", "लृ", "ळ्ळि", "ऌ"):
            assert convert(convert(dev, "devanagari", scheme), scheme, "devanagari") == dev


def test_our_roman_output_is_lossless_where_reference_tools_are_not():
    # these pairs collapse to the same string in indic-transliteration; here they stay distinct
    pairs = [("क्ह", "ख"), ("कइ", "कै"), ("क्इ", "कि"), ("अइ", "ऐ"), ("ऌ", "लृ")]
    for scheme in ("iast", "hk", "itrans"):
        for a, b in pairs:
            assert convert(a, "devanagari", scheme) != convert(b, "devanagari", scheme)


def test_other_tools_spellings_are_accepted_on_input():
    assert convert("ka~", "iast", "devanagari") == "कँ"
    assert convert("kal\u0324a", "iast", "devanagari") == "कळ"
    assert convert("kR^i", "itrans", "devanagari") == "कृ"
    assert convert("khushhuu", "itrans", "devanagari") == "खुषू"
    assert convert("a_i", "iast", "devanagari") == "अइ"           # Aksharamukha's separator
