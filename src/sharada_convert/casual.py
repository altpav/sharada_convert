"""Casual Roman spelling -> ranked Devanagari/Sharada candidates.

Casual spelling ("Vinayak", "Ganesh", "Deepak", "Tsrar") discards information
that the script needs: vowel length, retroflex vs dental, ś vs ṣ vs s,
nuktas, and which schwas are written. This module returns ranked candidates:

  1. expand ambiguities with phonological context (homorganic nasals,
     Sanskrit ṇatva, vocalic ṛ, nuktas/Kashmiri phonology, schwa priors),
  2. convert each candidate with the exact IAST engine,
  3. rank by prior + lexicon (WordfreqLexicon, SetLexicon, or KashmiriLexicon).
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass

from .core import convert

_VOWELS = {  # casual / IAST-folded grapheme -> [(IAST vowel/tag, weight)]
    "aa": [("ā", 1.0)],
    "ee": [("ī", 1.0)],
    "ii": [("ī", 1.0)],
    "oo": [("ū", 1.0)],
    "uu": [("ū", 1.0)],
    "ai": [("ai", 0.82), ("ā", 0.18)],
    "au": [("au", 1.0)],
    "ou": [("au", 1.0)],
    "ei": [("ai", 1.0)],
    "oe": [("{oe}", 0.90), ("o", 0.10)],
    "ooe": [("{ooe}", 1.0)],
    "ue": [("{ue}", 0.90), ("u", 0.10)],
    "uue": [("{uue}", 1.0)],
    "aw": [("{candra-e}", 0.55), ("{aw}", 0.25), ("au", 0.20)],
    # IAST/ISO exact vowel tokens so diacritic input never breaks tokenization
    "ā": [("ā", 1.0)],
    "ī": [("ī", 1.0)],
    "ū": [("ū", 1.0)],
    "ṛ": [("ṛ", 1.0)],
    "ṝ": [("ṝ", 1.0)],
    "ḷ": [("ḷ", 1.0)],
    "ḹ": [("ḹ", 1.0)],
    "ē": [("e", 1.0)],
    "ō": [("o", 1.0)],
    "a": [("a", 0.56), ("ā", 0.44)],
    "i": [("i", 0.55), ("ī", 0.45)],
    "u": [("u", 0.56), ("ū", 0.36), ("a", 0.08)],
    "e": [("e", 0.85), ("ai", 0.15)],
    "o": [("o", 0.90), ("{short-o}", 0.10)],
}

_CONS = {  # casual / IAST-folded grapheme -> [(IAST consonant(s), weight)]
    "chh": [("ch", 1.0)],
    "ksh": [("kṣ", 1.0)],
    "gny": [("jñ", 1.0)],
    "shh": [("ṣ", 1.0)],
    "tsh": [("ch\u093C", 0.70), ("tsh", 0.30)],
    "kh": [("kh", 0.92), ("kh\u093C", 0.08)],
    "gh": [("gh", 0.92), ("g\u093C", 0.08)],
    "ch": [("c", 0.80), ("ch", 0.20)],
    "jh": [("jh", 1.0)],
    "th": [("th", 0.65), ("ṭh", 0.35)],
    "dh": [("dh", 0.60), ("ḍh", 0.40)],
    "ph": [("ph", 1.0)],
    "bh": [("bh", 1.0)],
    "sh": [("ś", 0.50), ("ṣ", 0.50)],
    "ts": [("c\u093C", 0.55), ("ts", 0.45)],
    "gy": [("jñ", 0.90), ("gy", 0.10)],
    # IAST diacritic consonants
    "ś": [("ś", 1.0)], "ṣ": [("ṣ", 1.0)], "ṭ": [("ṭ", 1.0)], "ḍ": [("ḍ", 1.0)],
    "ṇ": [("ṇ", 1.0)], "ṅ": [("ṅ", 1.0)], "ñ": [("ñ", 1.0)],
    "ṃ": [("ṃ", 1.0)], "ṁ": [("ṃ", 1.0)], "ḥ": [("ḥ", 1.0)],
    "k": [("k", 1.0)], "g": [("g", 1.0)], "c": [("k", 0.60), ("c", 0.40)], "j": [("j", 1.0)],
    "t": [("t", 0.65), ("ṭ", 0.35)], "d": [("d", 0.60), ("ḍ", 0.40)],
    "n": [("n", 0.80), ("ṇ", 0.20)],
    "p": [("p", 1.0)], "b": [("b", 1.0)], "m": [("m", 1.0)], "y": [("y", 1.0)],
    "r": [("r", 1.0)], "l": [("l", 1.0)], "v": [("v", 1.0)], "w": [("v", 1.0)],
    "s": [("s", 0.70), ("ś", 0.30)], "h": [("h", 1.0)],
    "f": [("ph", 0.55), ("ph\u093C", 0.45)],
    "q": [("k", 0.55), ("k\u093C", 0.45)],
    "z": [("j", 0.55), ("j\u093C", 0.45)],
    "x": [("kṣ", 1.0)],
}

_KASHMIRI_VOWEL_OVERRIDES = {
    "a": [("a", 0.42), ("{oe}", 0.28), ("ā", 0.30)],
    "aa": [("ā", 0.65), ("{ooe}", 0.35)],
    "u": [("u", 0.45), ("{ue}", 0.35), ("ū", 0.20)],
    "uu": [("ū", 0.60), ("{uue}", 0.40)],
    "o": [("o", 0.55), ("{short-o}", 0.30), ("{candra-e}", 0.15)],
    "e": [("e", 0.65), ("{short-e}", 0.35)],
}
_KASHMIRI_CONS_OVERRIDES = {
    "ts": [("c\u093C", 0.85), ("ts", 0.15)],
    "tsh": [("ch\u093C", 0.85), ("tsh", 0.15)],
    "z": [("j\u093C", 0.78), ("j", 0.22)],
    "f": [("ph\u093C", 0.75), ("ph", 0.25)],
    "q": [("k\u093C", 0.75), ("k", 0.25)],
    "kh": [("kh", 0.75), ("kh\u093C", 0.25)],
    "gh": [("gh", 0.75), ("g\u093C", 0.25)],
}

_V_KEYS = sorted(_VOWELS, key=len, reverse=True)
_C_KEYS = sorted(_CONS, key=len, reverse=True)

SCHWA_FINAL_ADD_A = 0.70
SCHWA_MEDIAL_ADD_A = 0.36
RI_AS_VOCALIC_R = 0.22
RI_AS_VOCALIC_R_CLUSTER = 0.64

_VELARS = {"k", "kh", "g", "gh", "q"}
_PALATALS = {"c", "ch", "j", "jh", "ts", "tsh"}
_CORONALS = {"t", "th", "d", "dh"}
_LABIALS = {"p", "ph", "b", "bh", "f"}
_R_TRIGGERS = {"r", "ṛ", "ṝ", "ṣ"}
_NATVA_BLOCKERS = {"c", "ch", "j", "jh", "ṭ", "ṭh", "ḍ", "ḍh", "t", "th", "d", "dh", "ś", "s"}
_ONSET_CLUSTERS = {
    "kr", "kṣ", "kh", "gr", "gh", "tr", "tṣ", "dr", "dh", "pr", "ph", "br", "bh",
    "mr", "vr", "śr", "sr", "sk", "st", "sp", "sm", "sn", "sv", "sy",
    "ky", "ty", "dy", "ny", "vy", "śy",
}
_GLIDES = {"y", "v", "n", "r", "l", "s"}

# Initial curated Kashmiri seed lexicon (surnames, names, toponyms, common words).
# Community contributors can extend this via SetLexicon / KashmiriLexicon.
KASHMIRI_WORDS = (
    "कौल", "रैना", "धर", "पंडित", "पण्डित", "भट", "टिक्कू", "हक्सार", "नेहरू",
    "कचरू", "वांचू", "साप्रू", "मट्टू", "गंजू", "ज़ुत्शी", "ज़ालु", "वाज़",
    "कल्हण", "राजतरङ्गिणी", "ललद्यद", "नन्द", "हब्बा", "शारदा", "काश्मीर",
    "कश्मीर", "कऻशुर", "थऺन्य्", "मॏज", "कॏह", "च़्रार", "ज़बरवन", "विनायक",
    "गुलमर्ग", "पहलगाम", "सोनमर्ग", "अनंतनाग", "अनन्तनाग", "वितस्ता", "झेलम",
    "श्रीनगर", "अमरनाथ", "खीरभवानी", "शंकराचार्य", "हरिपरबत", "मार्तंड",
    "अवंतीपुर", "पंपोर", "बारामूला", "बडगाम", "कुपवाड़ा", "पुलवामा", "कुलगाम",
    "गांदरबल", "शोपियां", "अखनूर", "जम्मू", "डल", "वुलर", "नागिन",
)


def _graphemes(word):
    out, i = [], 0
    while i < len(word):
        for k in _V_KEYS:
            if word.startswith(k, i):
                out.append(("V", k))
                i += len(k)
                break
        else:
            for k in _C_KEYS:
                if word.startswith(k, i):
                    out.append(("C", k))
                    i += len(k)
                    break
            else:
                out.append(("X", word[i]))
                i += 1
    return out


def _vowel_opts(g, is_final, lang):
    if lang == "kashmiri" and g in _KASHMIRI_VOWEL_OVERRIDES:
        return list(_KASHMIRI_VOWEL_OVERRIDES[g])
    if is_final and g == "ai":
        return [("ai", 0.65), ("aī", 0.25), ("ā", 0.10)]
    return list(_VOWELS[g])


def _cons_opts(g, lang):
    if lang == "kashmiri" and g in _KASHMIRI_CONS_OVERRIDES:
        return list(_KASHMIRI_CONS_OVERRIDES[g])
    return list(_CONS[g])


def _options(graphemes, i, *, lang="auto", prev_bare=False, prev_c="", has_r_trigger=False):
    """Spellings for unit at i: [(iast, weight, graphemes_consumed, is_bare, last_c, next_r_trigger)]."""
    n = len(graphemes)
    kind, g = graphemes[i]
    nxt = graphemes[i + 1] if i + 1 < n else None
    nxt2 = graphemes[i + 2] if i + 2 < n else None

    def _upd_r(c_tok):
        if c_tok in _R_TRIGGERS:
            return True
        if c_tok in _NATVA_BLOCKERS:
            return False
        return has_r_trigger

    if kind == "V":
        # Direct vocalic Devanagari letter (e.g. from IAST input ṛ)
        if g in ("ṛ", "ṝ", "ḷ", "ḹ"):
            return [(g, 1.0, 1, False, "", True if g in ("ṛ", "ṝ") else has_r_trigger)]
        return [(v, w, 1, False, "", has_r_trigger) for v, w in _vowel_opts(g, nxt is None, lang)]
    if kind == "X":
        return [(g, 1.0, 1, False, "", has_r_trigger)]

    # Pure IAST mark tokens
    if g in ("ṃ", "ṁ", "ḥ"):
        return [(g, 1.0, 1, False, "", has_r_trigger)]

    c_list = _cons_opts(g, lang)
    if g == "n":
        if prev_bare and prev_c == "ṣ":
            c_list = [("ṇ", 0.90), ("n", 0.10)]
        elif has_r_trigger and nxt is not None:
            c_list = [("ṇ", 0.48), ("n", 0.52)]
        elif has_r_trigger:
            c_list = [("ṇ", 0.45), ("n", 0.55)]

    opts = []
    if nxt and nxt[0] == "V":
        v_list = _vowel_opts(nxt[1], i + 2 == n, lang)
        # Homorganic coherence after ṇ (e.g. paṇḍita)
        if prev_bare and prev_c == "ṇ" and g in ("t", "th", "d", "dh"):
            c_list = [(c, w * (1.8 if c.startswith(("ṭ", "ḍ")) else 0.35)) for c, w in c_list]
        for c, cw in c_list:
            nr = _upd_r(c)
            for v, vw in v_list:
                opts.append((c + v, cw * vw, 2, False, c, nr))
        if g == "r" and nxt[1] == "i":
            prev_was_c = i > 0 and graphemes[i - 1][0] == "C"
            strong_r = (
                (i == 0 and nxt2 is not None and nxt2[1] in ("sh", "ṣ", "ś"))
                or (prev_was_c and nxt2 is not None and nxt2[0] == "C" and nxt2[1] not in _GLIDES)
            )
            rw = RI_AS_VOCALIC_R_CLUSTER if strong_r else RI_AS_VOCALIC_R
            opts.append(("ṛ", rw, 2, False, "", True))
        elif g == "r" and nxt[1] == "u" and i > 0 and graphemes[i - 1][0] == "C":
            opts.append(("ṛ", 0.14, 2, False, "", True))
        return opts

    # No explicit following vowel: bare consonant or inherent 'a'
    if nxt is None:
        add_a = SCHWA_FINAL_ADD_A
    elif g == "r" and nxt[1] in ("n", "l"):
        # r + dental n/l typically spans a compound boundary (amar-nath) rather than rn cluster
        add_a = 0.60
    elif prev_bare and (g + nxt[1]) not in _ONSET_CLUSTERS and nxt[1] not in ("r", "y", "v", "l"):
        # Avoid unlikely 3-consonant clusters across morpheme boundaries (anant-nag, amar-nath)
        add_a = 0.62
    else:
        add_a = SCHWA_MEDIAL_ADD_A

    # Kashmiri final palatalization (thany -> th{oe}ny)
    if lang == "kashmiri" and g == "y" and nxt is None and prev_bare:
        add_a = 0.15

    # Homorganic nasal assimilation before a following consonant
    if g in ("n", "m") and nxt and nxt[0] == "C":
        nc = nxt[1]
        if g == "n" and nc in _VELARS:
            opts.extend([("ṃ", 0.45, 1, True, "ṃ", has_r_trigger),
                         ("ṅ", 0.38, 1, True, "ṅ", has_r_trigger),
                         ("n", 0.17, 1, True, "n", has_r_trigger)])
            return opts
        if g == "n" and nc in _PALATALS:
            opts.extend([("ṃ", 0.45, 1, True, "ṃ", has_r_trigger),
                         ("ñ", 0.35, 1, True, "ñ", has_r_trigger),
                         ("n", 0.20, 1, True, "n", has_r_trigger)])
            return opts
        if g == "n" and nc in _CORONALS:
            opts.extend([("ṃ", 0.45, 1, True, "ṃ", has_r_trigger),
                         ("ṇ", 0.28, 1, True, "ṇ", has_r_trigger),
                         ("n", 0.27, 1, True, "n", has_r_trigger)])
            return opts
        if g == "m" and nc in _LABIALS:
            opts.extend([("m", 0.55, 1, True, "m", has_r_trigger),
                         ("ṃ", 0.45, 1, True, "ṃ", has_r_trigger)])
            return opts
        opts.append(("ṃ", 0.50, 1, True, "ṃ", has_r_trigger))

    for c, cw in c_list:
        nr = _upd_r(c)
        opts.append((c + "a", cw * add_a, 1, False, c, nr))
        opts.append((c, cw * (1.0 - add_a), 1, True, c, nr))
    return opts


def _expand(graphemes, beam, *, lang="auto"):
    """Beam search over spellings: states[pos] = best (iast, logprob, prev_bare, prev_c, has_r)."""
    n = len(graphemes)
    states = [[] for _ in range(n + 1)]
    states[0] = [("", 0.0, False, "", False)]
    for i in range(n):
        if not states[i]:
            continue
        states[i] = sorted(states[i], key=lambda x: -x[1])[:beam]
        for text, lp, prev_bare, prev_c, has_r in states[i]:
            for t, w, used, is_bare, last_c, nr in _options(
                graphemes, i, lang=lang, prev_bare=prev_bare, prev_c=prev_c, has_r_trigger=has_r
            ):
                states[i + used].append((text + t, lp + math.log(max(w, 1e-9)), is_bare, last_c, nr))
    best = sorted(states[n], key=lambda x: -x[1])[:beam]
    return [(t, lp) for t, lp, *_ in best]


@dataclass
class Candidate:
    devanagari: str
    sharada: str
    iast: str
    score: float
    in_lexicon: bool
    prior: float


class WordfreqLexicon:
    """Hindi word list (wordfreq) as a lexicon. Optional dependency."""

    def __init__(self, lang="hi"):
        import wordfreq
        self._wf, self._lang = wordfreq, lang

    def zipf(self, dev):
        return self._wf.zipf_frequency(dev, self._lang)


class SetLexicon:
    """A lexicon from your own word list (Devanagari or Sharada strings), e.g. a
    community list of Kashmiri Pandit names. Optional per-word weights via a dict."""

    def __init__(self, words, weight=4.0):
        def _to_dev(w):
            if any(0x11180 <= ord(c) <= 0x11B7F for c in w):
                return convert(w, "sharada", "devanagari")
            return w

        if isinstance(words, dict):
            self._w = {_to_dev(k): v for k, v in words.items()}
        else:
            self._w = {_to_dev(w): weight for w in words}

    def zipf(self, dev):
        return self._w.get(dev, 0.0)


class KashmiriLexicon(SetLexicon):
    """Curated seed lexicon of Kashmiri names, surnames, toponyms, and words."""

    def __init__(self, extra=None, weight=4.5):
        words = {w: weight for w in KASHMIRI_WORDS}
        if extra:
            if isinstance(extra, dict):
                for k, v in extra.items():
                    words[k] = v
            else:
                for w in extra:
                    words[w] = weight
        super().__init__(words, weight=weight)


def _suggest_word(word, *, lexicon=None, top=5, beam=800, lexicon_weight=1.0, lang="auto"):
    cands = {}
    for iast, lp in _expand(_graphemes(word), beam, lang=lang):
        try:
            dev = convert(iast, "iast", "devanagari")
        except Exception:
            continue
        if dev not in cands or lp > cands[dev][1]:
            cands[dev] = (iast, lp)
    ranked = []
    for dev, (iast, lp) in cands.items():
        z = lexicon.zipf(dev) if lexicon else 0.0
        hit = z > 0
        score = lp + (lexicon_weight * (4.0 + z) if hit else 0.0)
        ranked.append(Candidate(dev, convert(dev, "devanagari", "sharada"), iast, score, hit, lp))
    ranked.sort(key=lambda c: -c.score)
    return ranked[:top]


def suggest(word, *, lexicon=None, top=5, beam=800, lexicon_weight=1.0, lang="auto"):
    """Ranked candidates for casual-Roman input (single word or multi-word phrase)."""
    if lang not in ("auto", "sanskrit", "hindi", "kashmiri"):
        raise ValueError("lang must be 'auto', 'sanskrit', 'hindi', or 'kashmiri'")
    w = word.strip().lower()
    if not w:
        return []
    tokens = w.split()
    if len(tokens) == 1:
        return _suggest_word(
            tokens[0], lexicon=lexicon, top=top, beam=beam,
            lexicon_weight=lexicon_weight, lang=lang,
        )

    # Multi-word phrase: run independent beams per word and combine top products
    per_word = [
        _suggest_word(
            tok, lexicon=lexicon, top=max(top, 5), beam=beam,
            lexicon_weight=lexicon_weight, lang=lang,
        )
        for tok in tokens
    ]
    if any(not lst for lst in per_word):
        return []
    combos = per_word[0]
    for nxt_list in per_word[1:]:
        merged = {}
        for c1 in combos:
            for c2 in nxt_list:
                dev = f"{c1.devanagari} {c2.devanagari}"
                sc = c1.score + c2.score
                if dev not in merged or sc > merged[dev].score:
                    merged[dev] = Candidate(
                        dev,
                        f"{c1.sharada} {c2.sharada}",
                        f"{c1.iast} {c2.iast}",
                        sc,
                        c1.in_lexicon and c2.in_lexicon,
                        c1.prior + c2.prior,
                    )
        combos = sorted(merged.values(), key=lambda c: -c.score)[:max(top * 3, 15)]
    return combos[:top]
