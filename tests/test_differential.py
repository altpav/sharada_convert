"""Differential regression test against Aksharamukha.

Passes only if the two tools agree everywhere EXCEPT in the pinned, documented
places (see AUDIT.md). If Aksharamukha changes behaviour, this test tells us.
Skipped when Aksharamukha is not installed."""
import unicodedata as u

import pytest

transliterate = pytest.importorskip("aksharamukha.transliterate")

from sharada_convert import convert
from sharada_convert import _data as D
from corpus import syllables, conjuncts

NFC = lambda s: u.normalize("NFC", s)
KS = set(range(0x11B60, 0x11B68))


def aks(src, dst, items):
    out = transliterate.process(src, dst, "\n".join(items)).split("\n")
    assert len(out) == len(items)
    return [x.replace("\u200c", "") for x in out]  # Aksharamukha appends ZWNJ after final virama


# Pinned disagreements (hex code points), all explained in AUDIT.md
SHR2DEV_DIFFS = {"111C4", "111C7", "111CB", "111CE", "111CF", "111DB", "111DC",
                 "11B60", "11B61", "11B62", "11B63", "11B64", "11B65", "11B66", "11B67"}
DEV2SHR_DIFFS = {"900", "90D", "90E", "911", "912", "93A", "93B", "945", "946", "949",
                 "94A", "94E", "956", "957", "970", "972", "973", "974", "976", "977",
                 "A8FB", "A8FC"}


def test_single_character_disagreements_are_exactly_the_documented_set():
    shr = [chr(c) for c in list(range(0x11180, 0x111E0)) + sorted(KS)]
    got = aks("Sharada", "Devanagari", shr)
    diff = {f"{ord(s):X}" for s, g in zip(shr, got)
            if NFC(convert(s, "sharada", "devanagari")) != NFC(g)}
    assert diff == SHR2DEV_DIFFS

    dev = ([chr(d) for d, _ in D.DEV2SHR_PAIRS] + [chr(0x950)] +
           [chr(c) for c in (0x90E, 0x912, 0x973, 0x972, 0x974, 0x975, 0x976, 0x977, 0x90D, 0x911)])
    got = aks("Devanagari", "Sharada", dev)
    diff = {f"{ord(s):X}" for s, g in zip(dev, got)
            if NFC(convert(s, "devanagari", "sharada")) != NFC(g)}
    assert diff == DEV2SHR_DIFFS


def test_all_conjuncts_agree_exactly():
    items = conjuncts()
    got = aks("Sharada", "Devanagari", items)
    assert [NFC(convert(i, "sharada", "devanagari")) for i in items] == [NFC(g) for g in got]


def test_all_standard_syllables_agree_except_known_sha_nukta_letter():
    syl = [s for s in syllables() if not (set(map(ord, s)) & KS)]
    sha_nukta = chr(0x111AF) + chr(0x111CA)
    # Sharada -> Devanagari: only Aksharamukha's SHA+nukta -> U+0979 (ZHA) choice differs
    got = aks("Sharada", "Devanagari", syl)
    bad = [s for s, g in zip(syl, got) if NFC(convert(s, "sharada", "devanagari")) != NFC(g)]
    assert bad and all(s.startswith(sha_nukta) for s in bad)
    # Devanagari -> Sharada: complete agreement
    dev = [convert(s, "sharada", "devanagari") for s in syl]
    got = aks("Devanagari", "Sharada", dev)
    assert [NFC(convert(d, "devanagari", "sharada")) for d in dev] == [NFC(g) for g in got]


def test_iast_agreement_on_standard_words():
    words = ["vināyaka", "kṣatriya", "saṃskṛtam", "śāradā", "kāśmīra", "brahmā",
             "jñāna", "agni", "īśvara", "ṛṣi", "kailāsa", "gaṅgā", "ātmā"]
    got = aks("IAST", "Sharada", words)
    assert [convert(w, "iast", "sharada") for w in words] == [NFC(g) for g in got]


def test_aksharamukha_still_does_not_emit_unicode_17_signs():
    """The reason this project exists. When this test starts failing,
    Aksharamukha has gained support: update AUDIT.md and drop the pins."""
    out = aks("Devanagari", "Sharada", ["क\u093A"])[0]
    assert chr(0x11B60) not in out
