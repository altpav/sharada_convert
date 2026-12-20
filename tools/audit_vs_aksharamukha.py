"""Differential audit: compare this converter with Aksharamukha on the same inputs.

Every disagreement is bucketed so it can be judged, not assumed wrong.
Usage: PYTHONPATH=src:tests python3 tools/audit_vs_aksharamukha.py
"""
import collections, json, sys
import unicodedata as u
from aksharamukha import transliterate

from sharada_convert import convert
from sharada_convert import _data as D
from corpus import syllables, conjuncts

NFC = lambda s: u.normalize("NFC", s)
SEP = "\n"


def aksha(src, dst, items):
    out = transliterate.process(src, dst, SEP.join(items)).split(SEP)
    assert len(out) == len(items), "batching misaligned"
    return out


def cps(s): return " ".join(f"{ord(c):04X}" for c in s)


def audit(name, items, src, dst, ours_src, ours_dst, buckets):
    theirs = aksha(src, dst, items)
    diffs = 0
    for item, t in zip(items, theirs):
        o = convert(item, ours_src, ours_dst)
        if NFC(o) != NFC(t):
            diffs += 1
            key = classify(item, o, t)
            buckets[(name, key)].append((cps(item), cps(o), cps(t)))
    print(f"{name}: {len(items)} inputs, {diffs} disagreements")
    return diffs


def classify(item, ours, theirs):
    if any(0x11B60 <= ord(c) <= 0x11B67 for c in item + ours):
        return "Unicode-17 Kashmiri signs"
    if any(ord(c) in (0x111CB, 0x111CC) for c in theirs):
        return "legacy 111CB/111CC workaround (Aksharamukha)"
    if any(0x111C4 == ord(c) for c in theirs + item):
        return "OM: 111C4 vs recommended sequence"
    return "other"


def main():
    buckets = collections.defaultdict(list)
    # 1. every single assigned/relevant code point, both directions
    shr_all = [chr(c) for c in range(0x11180, 0x111E0)] + [chr(c) for c in range(0x11B60, 0x11B68)]
    dev_all = [chr(d) for d, _ in D.DEV2SHR_PAIRS] + [chr(0x950)] + \
              [chr(c) for c in D.NUKTA_DECOMPOSITIONS] + [chr(c) for c in (0x90E, 0x912, 0x973, 0x972, 0x974, 0x975, 0x976, 0x977, 0x90D, 0x911)]
    audit("single Sharada -> Devanagari", shr_all, "Sharada", "Devanagari", "sharada", "devanagari", buckets)
    audit("single Devanagari -> Sharada", dev_all, "Devanagari", "Sharada", "devanagari", "sharada", buckets)
    # 2. syllables and conjuncts
    syl = syllables()
    audit("syllables Sharada -> Devanagari", syl, "Sharada", "Devanagari", "sharada", "devanagari", buckets)
    con = conjuncts()
    audit("conjuncts Sharada -> Devanagari", con, "Sharada", "Devanagari", "sharada", "devanagari", buckets)
    dsyl = [convert(s, "sharada", "devanagari") for s in syl]
    audit("syllables Devanagari -> Sharada", dsyl, "Devanagari", "Sharada", "devanagari", "sharada", buckets)
    # 3. IAST
    isyl = [convert(s, "sharada", "iast") for s in syl if not any(0x11B60 <= ord(c) <= 0x11B67 for c in s)]
    audit("syllables IAST -> Sharada", isyl, "IAST", "Sharada", "iast", "sharada", buckets)
    words = ["vināyaka", "kṣatriya", "saṃskṛtam", "śāradā", "kāśmīra", "brahmā", "jñāna", "oṃ", "agni", "īśvara", "ṛṣi", "laḻ", "kailāsa"]
    audit("words IAST -> Sharada", words, "IAST", "Sharada", "iast", "sharada", buckets)

    print("\n=== disagreement buckets ===")
    summary = {}
    for (name, key), rows in sorted(buckets.items()):
        print(f"{name} | {key}: {len(rows)}   e.g. input[{rows[0][0]}] ours[{rows[0][1]}] aksharamukha[{rows[0][2]}]")
        summary[f"{name} | {key}"] = {"count": len(rows), "examples": rows[:3]}
    json.dump(summary, open("tools/audit_result.json", "w"), ensure_ascii=False, indent=1)


main()
