"""Hand-written code point tables for Sharada <-> Devanagari.

Nothing here is generated from names. The tests (tests/test_tables_vs_ucd.py)
verify every pair independently against the Unicode Character Database and the
Unicode 18.0 Sharada Supplement chart, so a typo in this file fails the suite.
"""

import unicodedata as _unicodedata

# --- 1:1 code point pairs (Devanagari, Sharada) ---------------------------
CONSONANTS = [
    (0x0915, 0x11191), (0x0916, 0x11192), (0x0917, 0x11193), (0x0918, 0x11194),
    (0x0919, 0x11195), (0x091A, 0x11196), (0x091B, 0x11197), (0x091C, 0x11198),
    (0x091D, 0x11199), (0x091E, 0x1119A), (0x091F, 0x1119B), (0x0920, 0x1119C),
    (0x0921, 0x1119D), (0x0922, 0x1119E), (0x0923, 0x1119F), (0x0924, 0x111A0),
    (0x0925, 0x111A1), (0x0926, 0x111A2), (0x0927, 0x111A3), (0x0928, 0x111A4),
    (0x092A, 0x111A5), (0x092B, 0x111A6), (0x092C, 0x111A7), (0x092D, 0x111A8),
    (0x092E, 0x111A9), (0x092F, 0x111AA), (0x0930, 0x111AB), (0x0932, 0x111AC),
    (0x0933, 0x111AD), (0x0935, 0x111AE), (0x0936, 0x111AF), (0x0937, 0x111B0),
    (0x0938, 0x111B1), (0x0939, 0x111B2),
]
INDEPENDENT_VOWELS = [
    (0x0905, 0x11183), (0x0906, 0x11184), (0x0907, 0x11185), (0x0908, 0x11186),
    (0x0909, 0x11187), (0x090A, 0x11188), (0x090B, 0x11189), (0x0960, 0x1118A),
    (0x090C, 0x1118B), (0x0961, 0x1118C), (0x090F, 0x1118D), (0x0910, 0x1118E),
    (0x0913, 0x1118F), (0x0914, 0x11190),
]
VOWEL_SIGNS = [
    (0x093E, 0x111B3), (0x093F, 0x111B4), (0x0940, 0x111B5), (0x0941, 0x111B6),
    (0x0942, 0x111B7), (0x0943, 0x111B8), (0x0944, 0x111B9), (0x0962, 0x111BA),
    (0x0963, 0x111BB), (0x0947, 0x111BC), (0x0948, 0x111BD), (0x094B, 0x111BE),
    (0x094C, 0x111BF),
]
# The 8 Kashmiri signs (Unicode 17, Sharada Supplement). Cross-references are
# taken verbatim from the Unicode 18.0 chart U11B60.pdf.
KASHMIRI_VOWEL_SIGNS = [
    (0x093A, 0x11B60),  # OE
    (0x093B, 0x11B61),  # OOE
    (0x0956, 0x11B62),  # UE
    (0x0957, 0x11B63),  # UUE
    (0x0946, 0x11B64),  # SHORT E
    (0x094A, 0x11B65),  # SHORT O
    (0x0945, 0x11B66),  # CANDRA E
    (0x0949, 0x11B67),  # CANDRA O
]
KASHMIRI_SIGN_NAMES = {
    0x11B60: "SHARADA VOWEL SIGN OE", 0x11B61: "SHARADA VOWEL SIGN OOE",
    0x11B62: "SHARADA VOWEL SIGN UE", 0x11B63: "SHARADA VOWEL SIGN UUE",
    0x11B64: "SHARADA VOWEL SIGN SHORT E", 0x11B65: "SHARADA VOWEL SIGN SHORT O",
    0x11B66: "SHARADA VOWEL SIGN CANDRA E", 0x11B67: "SHARADA VOWEL SIGN CANDRA O",
}
SIGNS_AND_MARKS = [
    (0x0901, 0x11180), (0x0902, 0x11181), (0x0903, 0x11182),  # candrabindu, anusvara, visarga
    (0x094D, 0x111C0),  # virama
    (0x093D, 0x111C1),  # avagraha
    (0x1CF5, 0x111C2), (0x1CF6, 0x111C3),  # jihvamuliya, upadhmaniya (Vedic Extensions)
    (0x0964, 0x111C5), (0x0965, 0x111C6),  # danda, double danda
    (0x0970, 0x111C7),  # abbreviation sign
    (0x093C, 0x111CA),  # nukta
    (0x094E, 0x111CE),  # prishthamatra e
    (0x0900, 0x111CF),  # inverted candrabindu
    (0xA8FC, 0x111DB),  # siddham
    (0xA8FB, 0x111DC),  # headstroke
]
DIGITS = [(0x0966 + i, 0x111D0 + i) for i in range(10)]

DEV2SHR_PAIRS = (CONSONANTS + INDEPENDENT_VOWELS + VOWEL_SIGNS +
                 KASHMIRI_VOWEL_SIGNS + SIGNS_AND_MARKS + DIGITS)

# --- special cases ---------------------------------------------------------
OM_DEV = 0x0950
OM_SHARADA_DISCOURAGED = 0x111C4              # chart: use is discouraged
OM_SHARADA_SEQUENCE = "\U0001118F\U00011180"  # chart: recommended sequence

# Sharada characters with no Devanagari counterpart. They are preserved
# unchanged (with a warning) rather than guessed.
SHARADA_WITHOUT_DEVANAGARI = {
    0x111C8: "SEPARATOR", 0x111C9: "SANDHI MARK",
    0x111CB: "VOWEL MODIFIER MARK", 0x111CC: "EXTRA SHORT VOWEL MARK",
    0x111CD: "SUTRA MARK", 0x111DA: "EKAM", 0x111DD: "CONTINUATION SIGN",
    0x111DE: "SECTION MARK-1", 0x111DF: "SECTION MARK-2",
}

# Precomposed Devanagari nukta letters -> base + nukta (NFC composes three of
# these, so they appear in ordinary NFC text and must be handled).
NUKTA = 0x093C
NUKTA_DECOMPOSITIONS = {
    0x0958: 0x0915, 0x0959: 0x0916, 0x095A: 0x0917, 0x095B: 0x091C,
    0x095C: 0x0921, 0x095D: 0x0922, 0x095E: 0x092B, 0x095F: 0x092F,
    0x0929: 0x0928, 0x0931: 0x0930, 0x0934: 0x0933,
}

# Kashmiri independent vowels that the proposal (L2/23-122) clearly writes as
# independent vowel + new sign. Devanagari letter -> Sharada sequence.
KASHMIRI_INDEPENDENT = {
    0x090E: "\U0001118D\U00011B64",  # short e  = E + SHORT E
    0x0912: "\U0001118F\U00011B65",  # short o  = O + SHORT O
    0x0973: "\U00011183\U00011B60",  # oe       = A + OE (example in proposal 4.1)
}
# Devanagari independent letters whose Sharada spelling is NOT settled across
# Unicode / primers (2002 vs 2009 reforms and alternative base letters).
# In strict mode these are flagged, never guessed.
AMBIGUOUS_DEVANAGARI_INDEPENDENT = {
    0x0972: "CANDRA A", 0x0974: "OOE", 0x0975: "AW", 0x0976: "UE", 0x0977: "UUE",
    0x090D: "CANDRA E", 0x0911: "CANDRA O",
}

# Dependent Devanagari vowel signs that have no 1:1 Sharada code point.
KASHMIRI_2009_EXTRA_SIGNS = {
    0x094F: "VOWEL SIGN AW",  # 2009 Kashmiri Devanagari reform (/ɔ/)
}
EXTRA_DEVANAGARI_VOWEL_SIGNS = {
    0x094F: "VOWEL SIGN AW",
    0x0955: "VOWEL SIGN CANDRA LONG E",
    0xA8FF: "VOWEL SIGN AY",
}

# Opt-in Kashmiri orthography profiles (r12a.github.io/scripts/{shrd,deva}/ks,
# L2/23-122, L2/08-250, L2/09-311). Never used in strict mode.
KASHMIRI_PROFILE_BASE_INDEPENDENT = {
    0x0973: "\U00011183\U00011B60",  # ॳ /ə/
    0x0974: "\U00011183\U00011B61",  # ॴ /əː/
    0x0976: "\U00011183\U00011B62",  # ॶ /ɨ/
    0x0977: "\U00011183\U00011B63",  # ॷ /ɨː/
    0x090E: "\U0001118D\U00011B64",  # ऎ /e/
    0x0912: "\U0001118F\U00011B65",  # ऒ /o/
    0x090D: "\U0001118D\U00011B66",  # ऍ
    0x0911: "\U00011183\U00011B67",  # ऑ /ɔː/
}
KASHMIRI_2009_EXTRA_DEV2SHR = {
    0x094F: "\U00011B66",             # ◌ॏ (2009 /ɔ/) -> CANDRA E
    0x0975: "\U00011183\U00011B66",   # ॵ (2009 /ɔ/) -> A + CANDRA E
}
KASHMIRI_2009_EXTRA_SHR2DEV = {
    "\U00011B66": "\u094F",
    "\U00011183\U00011B66": "\u0975",
}
KASHMIRI_2002_EXTRA_DEV2SHR = {
    0x0972: "\U00011183\U00011B66",   # ॲ -> A + CANDRA E
}
KASHMIRI_2002_EXTRA_SHR2DEV = {
    "\U00011183\U00011B66": "\u0972",
}
PROFILES = ("strict", "kashmiri", "kashmiri_2009", "kashmiri_2002")

# --- block ranges ----------------------------------------------------------
DEVANAGARI_RANGES = [(0x0900, 0x097F), (0xA8E0, 0xA8FF), (0x1CD0, 0x1CFF), (0x11B00, 0x11B5F)]
SHARADA_RANGES = [(0x11180, 0x111DF), (0x11B60, 0x11B7F)]
# Script-neutral Vedic combining accent marks (Mn only; spacing signs like
# U+1CD3, U+1CE9-1CF3, U+1CFA are not passed through silently).
VEDIC_NEUTRAL = set(range(0x0951, 0x0955)) | {
    cp for cp in range(0x1CD0, 0x1D00)
    if cp not in (0x1CF5, 0x1CF6) and _unicodedata.category(chr(cp)) == "Mn"
}
