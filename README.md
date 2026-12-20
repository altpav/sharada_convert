# sharada-convert

### Example 1: Exact Prayer Line (Devanagari ⇄ Sharada)
```python
from sharada_convert import convert

text = "ॐ नमः शिवाय। श्री गणेशाय नमः॥"
sharada = convert(text, "devanagari", "sharada")
# -> '𑆏𑆀 𑆤𑆩𑆂 𑆯𑆴𑆮𑆳𑆪𑇅 𑆯𑇀𑆫𑆵 𑆓𑆟𑆼𑆯𑆳𑆪 𑆤𑆩𑆂𑇆'
assert convert(sharada, "sharada", "devanagari") == text
```

### Example 2: Casual Typing Picker (When You Only Know Rough English Spelling)
```python
from sharada_convert import suggest, KashmiriLexicon, SetLexicon

for c in suggest("Vinayak Kaul", lang="kashmiri", lexicon=KashmiriLexicon(), top=3):
    print(c.devanagari, c.sharada, round(c.score, 2), c.in_lexicon)
# विनायक कौल 𑆮𑆴𑆤𑆳𑆪𑆑 𑆑𑆿𑆬 13.39 True
# विनयक कौल 𑆮𑆴𑆤𑆪𑆑 𑆑𑆿𑆬 5.23 False
# वीनयक कौल 𑆮𑆵𑆤𑆪𑆑 𑆑𑆿𑆬 5.03 False

# Community word lists accept either Devanagari or Sharada strings
suggest("kaul", lexicon=SetLexicon(["𑆑𑆿𑆬"]), top=1)
```

### Example 3: Real Kashmiri Sentence (Strict Audit vs. `kashmiri_2009` Profile + Readable Pronunciation)
```python
from sharada_convert import convert, convert_with_report

ks = "क\u093Bशुर ज़बान त\u093A शारदा लिपि। म\u094Fज, थ\u093Aन्य्, च़्रार त\u093A ज़बरवन।"

# 1. Strict mode preserves U+094F (ॏ) and warns rather than guessing
_, warnings = convert_with_report(ks, "devanagari", "sharada", profile="strict")
# -> [('unmapped', 28, 'ॏ', "DEVANAGARI VOWEL SIGN AW (2009 Kashmiri orthography) ...")]

# 2. kashmiri_2009 profile converts the whole sentence cleanly into Unicode 17/18 Sharada
shr, _ = convert_with_report(ks, "devanagari", "sharada", profile="kashmiri_2009")
# -> '𑆑𑭡𑆯𑆶𑆫 𑆘𑇊𑆧𑆳𑆤 𑆠𑭠 𑆯𑆳𑆫𑆢𑆳 𑆬𑆴𑆥𑆴𑇅 𑆩𑭦𑆘, 𑆡𑭠𑆤𑇀𑆪𑇀, 𑆖𑇊𑇀𑆫𑆳𑆫 𑆠𑭠 𑆘𑇊𑆧𑆫𑆮𑆤𑇅'

# 3. Readable ISO 15919 from Sharada (schwa deletion + Kashmiri palatalization ʲ)
convert(shr, "sharada", "iso15919", profile="kashmiri_2009", mode="readable", reading_lang="kashmiri")
# -> 'kạ̄śur zabān tạ śāradā lipi| môj, thạnʲ, tsrār tạ zabaravan|'
```

### Example 4: Historical Manuscripts (Prishthamatra Vowels, Digits, Avagraha, Unmapped Marks)
```python
from sharada_convert import convert, convert_with_report

ms = "॥ १२३ ॥ सोऽहम्। क\u094Eव\u094E\u0947 क\u094E\u093E \U00011B00"
shr_ms, warns = convert_with_report(ms, "devanagari", "sharada")
# shr_ms -> '𑇆 𑇑𑇒𑇓 𑇆 𑆱𑆾𑇁𑆲𑆩𑇀𑇅 𑆑𑇎𑆮𑇎𑆼 𑆑𑇎𑆳 𑬀'
# warns  -> [('unmapped', 26, '𑬀', 'no Sharada equivalent; preserved')]

clean = "॥ १२३ ॥ सोऽहम्। क\u094Eव\u094E\u0947 क\u094E\u093E"
convert(clean, "devanagari", "iso15919")
# -> "|| {1}{2}{3} || sō'ham| k{prishthamatra-e}v{prishthamatra-e}{+e} k{prishthamatra-e}{+aa}"
convert(clean, "devanagari", "iast", mode="readable")
# -> "|| 123 || so'ham| kevai ko"
```

### Example 5: Auditing & Upgrading Older Pre-2025 Sharada Archives
```python
from sharada_convert import find_legacy_kashmiri_candidates, upgrade_legacy_kashmiri

legacy = "𑆑𑆳\U000111CB𑆯𑆶𑆫 𑆖𑇊\U000111CB𑆫𑆳𑆫 𑆑\U000111CC𑆬"
find_legacy_kashmiri_candidates(legacy)
# -> [(0, '𑆑𑆳𑇋'), (7, '𑆖𑇊𑇋'), (14, '𑆑𑇌')]

upgraded, changes = upgrade_legacy_kashmiri(legacy)
# upgraded -> '𑆑𑭡𑆯𑆶𑆫 𑆖𑇊𑭠𑆫𑆳𑆫 𑆑𑭢𑆬'
# changes contains (index, old_seq, new_seq, reason) for human review
```

### Example 6: Multi-Document 3-Script Reader & Cross-Script Search
```python
from sharada_convert import convert, convert_with_report

corpus = [
    ("kashmiri", "kashmiri_2009", "गुलमर्ग त\u093A सोनमर्ग छु क\u093Bशुर मुल्कुक स\u094Fन्दर्य।"),
    ("sanskrit", "strict", "इति श्री कल्हण विरचिता राजतरङ्गिणी समाप्तः॥ १॥"),
]

index = []
for lang, prof, dev_text in corpus:
    shr, warns = convert_with_report(dev_text, "devanagari", "sharada", profile=prof)
    iso = convert(shr, "sharada", "iso15919", profile=prof, mode="readable", reading_lang=lang)
    index.append({"lang": lang, "sharada": shr, "devanagari": dev_text, "readable": iso, "warnings": warns})

# Search Sharada documents using a Devanagari or Roman query
query_shr = convert("गुलमर्ग", "devanagari", "sharada")
hits = [doc["lang"] for doc in index if query_shr in doc["sharada"]]  # -> ['kashmiri']
```

---