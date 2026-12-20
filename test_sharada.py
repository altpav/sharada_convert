from sharada_convert import (
    convert,
    convert_with_report,
    suggest,
    SetLexicon,
    KashmiriLexicon,
    find_legacy_kashmiri_candidates,
    upgrade_legacy_kashmiri,
)

# 100% deterministic when text is in Devanagari
text = "ॐ नमः शिवाय। श्री गणेशाय नमः॥"
sharada = convert(text, "devanagari", "sharada")
back = convert(sharada, "sharada", "devanagari")

print("Sharada:  ", sharada)
print("Roundtrip:", back == text)

text1 = "दीप पहलवान, गीता पहलवान, मैं बेरोज़गार हूँ।"
sharada1 = convert(text1, "devanagari", "sharada")
back1 = convert(sharada1, "sharada", "devanagari")

print("sharada: ", sharada1)
print("roundtrip:", back1 == text1)

# suggest() will return Devanagari + Sharada canditates
lex = KashmiriLexicon()
for phrase in ["Deep Kaul", "Lal Ded", "tsrar"]:
    cands = suggest(phrase, lang="kashmiri", lexicon=lex, top=3)
    print(phrase, "->", [(c.devanagari, c.sharada, round(c.score, 2), c.in_lexicon) for c in cands])

ks_text = "क\u093Bशुर ज़बान त\u093A शारदा लिपि। म\u094Fज, थ\u093Aन्य्, च़्रार त\u093A ज़बरवन।"

## Strict mode flags U+094F instead of guessing
out_strict, warns = convert_with_report(ks_text, "devanagari", "sharada", profile="strict")
print("Strict warnings:", warns)

## Kashmiri 2009 profile converts the whole sentence cleanly
out_ks, warns_ks = convert_with_report(ks_text, "devanagari", "sharada", profile="kashmiri_2009")
print("Sharada (2009): ", out_ks)
print("2009 warnings:  ", warns_ks)

## Generate readable pronunciation directly from Sharada
readable = convert(out_ks, "sharada", "iso15919", profile="kashmiri_2009", mode="readable", reading_lang="kashmiri")
print("Readable ISO:   ", readable)

ms = "॥ १२३ ॥ सोऽहम्। क\u094Eव\u094E\u0947 क\u094E\u093E \U00011B00"
shr_ms, warns = convert_with_report(ms, "devanagari", "sharada")
print("Manuscript Sharada:", shr_ms)
print("Audit warnings:    ", warns)

# Prishthamatra Vowels
clean = "॥ १२३ ॥ सोऽहम्। क\u094Eव\u094E\u0947 क\u094E\u093E"
print("Lossless ISO 15919:", convert(clean, "devanagari", "iso15919"))
print("Readable IAST:     ", convert(clean, "devanagari", "iast", mode="readable"))

# support for old Sharada script (wip)
legacy_doc = "𑆑𑆳\U000111CB𑆯𑆶𑆫 𑆖𑇊\U000111CB𑆫𑆳𑆫 𑆑\U000111CC𑆬"
print("Flagged spans:", find_legacy_kashmiri_candidates(legacy_doc))

upgraded, changes = upgrade_legacy_kashmiri(legacy_doc)
print("Upgraded text:", upgraded)
for idx, old, new, note in changes:
    print(f"  @{idx}: {old} -> {new} ({note})")

# multi-doc
corpus = [
    ("kashmiri", "kashmiri_2009", "गुलमर्ग त\u093A सोनमर्ग छु क\u093Bशुर मुल्कुक स\u094Fन्दर्य।"),
    ("sanskrit", "strict", "इति श्री कल्हण विरचिता राजतरङ्गिणी समाप्तः॥ १॥"),
]

index = []
for lang, prof, dev_text in corpus:
    shr, warns = convert_with_report(dev_text, "devanagari", "sharada", profile=prof)
    iso_read = convert(shr, "sharada", "iso15919", profile=prof, mode="readable", reading_lang=lang)
    index.append({"lang": lang, "sharada": shr, "devanagari": dev_text, "readable": iso_read, "warnings": warns})
    print(f"[{lang}]\n  SHR: {shr}\n  DEV: {dev_text}\n  ISO: {iso_read}")

## search Sharada doc using a Devanagari (or IAST/ISO) query
query_shr = convert("गुलमर्ग", "devanagari", "sharada")
hits = [doc["lang"] for doc in index if query_shr in doc["sharada"]]
print("Search hits:", hits)
