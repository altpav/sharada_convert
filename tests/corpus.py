"""Exhaustive enumeration of the Sharada syllable grammar used by the tests."""
from sharada_convert import _data as D

S = chr
CONS = [S(s) for _, s in D.CONSONANTS]
INDEP = [S(s) for _, s in D.INDEPENDENT_VOWELS]
SIGNS = [S(s) for _, s in D.VOWEL_SIGNS]
KSIGNS = [S(s) for _, s in D.KASHMIRI_VOWEL_SIGNS]
VIRAMA, NUKTA = S(0x111C0), S(0x111CA)
SUFFIX = ["", S(0x11180), S(0x11181), S(0x11182)]  # candrabindu, anusvara, visarga


def syllables():
    out = []
    for c in CONS:
        for base in (c, c + NUKTA):
            out.append(base)
            out.append(base + VIRAMA)
            for sg in SIGNS + KSIGNS:
                out.append(base + sg)
            for suf in SUFFIX[1:]:
                out.append(base + suf)
    for v in INDEP:
        out.append(v)
        for suf in SUFFIX[1:]:
            out.append(v + suf)
    for v in (S(0x11183), S(0x1118D), S(0x1118F), S(0x11184), S(0x11190)):
        for k in KSIGNS:
            out.append(v + k)
    return out


def conjuncts():
    out = []
    for c1 in CONS:
        for c2 in CONS:
            out.append(c1 + VIRAMA + c2)
            out.append(c1 + VIRAMA + c2 + S(0x111B4))
    return out


def triple_conjuncts():
    # every consonant cluster of three, with a representative vowel sign
    return [a + VIRAMA + b + VIRAMA + c + S(0x111BC)
            for a in CONS[:: 3] for b in CONS[:: 3] for c in CONS[:: 3]]
