"""Table-driven Roman schemes (IAST, ISO 15919, Harvard-Kyoto, ITRANS) <-> Devanagari.

Roman output in lossless mode is strictly bijective: wherever plain
concatenation would be read back differently (k+h vs kh, a+i vs ai, bare
consonant + independent vowel, ...) a scheme-specific separator is inserted.
The writer proves this by re-tokenising its own output and fixing the first
mismatch until stable.

Readable mode (`mode="readable"`) produces clean publication Romanization with
optional Hindi/Kashmiri schwa deletion and Kashmiri palatalization (`ʲ`).
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

from . import _data as _D

VIRAMA = "\u094D"
NUKTA = "\u093C"
NUKTA_TAG = "{nukta}"
JOIN = "`"

VOWEL_SIGN_OF = {
    "अ": "", "आ": "ा", "इ": "ि", "ई": "ी", "उ": "ु", "ऊ": "ू", "ऋ": "ृ",
    "ॠ": "ॄ", "ऌ": "ॢ", "ॡ": "ॣ", "ए": "े", "ऐ": "ै", "ओ": "ो", "औ": "ौ",
}
SIGN_TO_INDEP = {v: k for k, v in VOWEL_SIGN_OF.items() if v}

KASHMIRI_TAGS = {
    "\u093A": "{oe}", "\u093B": "{ooe}", "\u0956": "{ue}", "\u0957": "{uue}",
    "\u0946": "{short-e}", "\u094A": "{short-o}", "\u0945": "{candra-e}",
    "\u0949": "{candra-o}",
}
EXTRA_VOWEL_SIGN_TAGS = {
    "\u094E": "{prishthamatra-e}",
    "\u094F": "{aw}",
    "\u0955": "{candra-long-e}",
    "\uA8FF": "{ay}",
}
ALL_SIGN_TAGS = {**KASHMIRI_TAGS, **EXTRA_VOWEL_SIGN_TAGS}
_TAG_TO_SIGN = {v: k for k, v in ALL_SIGN_TAGS.items()}

# Secondary vowel signs that can follow U+094E (PRISHTHAMATRA E) in historical
# compound vowels (e.g. कॎे = kai, कॎा = ko, कॎो = kau).
_SECONDARY_SIGN_NAMES = {
    "ा": "aa", "ि": "i", "ी": "ii", "ु": "u", "ू": "uu", "ृ": "r", "ॄ": "rr",
    "ॢ": "l", "ॣ": "ll", "े": "e", "ै": "ai", "ो": "o", "ौ": "au",
    "\u093A": "oe", "\u093B": "ooe", "\u0956": "ue", "\u0957": "uue",
    "\u0946": "short-e", "\u094A": "short-o", "\u0945": "candra-e",
    "\u0949": "candra-o", "\u094F": "aw", "\u0955": "candra-long-e", "\uA8FF": "ay",
}
_PSIGN_TO_SIGN = {f"{{+{name}}}": ch for ch, name in _SECONDARY_SIGN_NAMES.items()}
_SIGN_TO_PSIGN = {ch: f"{{+{name}}}" for ch, name in _SECONDARY_SIGN_NAMES.items()}

EXTRA_CONS_TAGS = {
    "\u0979": "{zha}",
    "\u0978": "{marwari-dda}",
    "\u097A": "{heavy-ya}",
    "\u097B": "{sindhi-gga}",
    "\u097C": "{sindhi-jja}",
    "\u097E": "{sindhi-ddda}",
    "\u097F": "{sindhi-bba}",
}
_TAG_TO_EXTRA_CONS = {v: k for k, v in EXTRA_CONS_TAGS.items()}

EXTRA_INDEP_TAGS = {
    "\u0972": "{letter-candra-a}",
    "\u0974": "{letter-ooe}",
    "\u0975": "{letter-aw}",
    "\u0976": "{letter-ue}",
    "\u0977": "{letter-uue}",
    "\u090D": "{letter-candra-e}",
    "\u0911": "{letter-candra-o}",
    "\u0904": "{letter-short-a}",
}
_TAG_TO_EXTRA_INDEP = {v: k for k, v in EXTRA_INDEP_TAGS.items()}

OTHER_TAGS = {
    "\u1CF5": "{jihvamuliya}",
    "\u1CF6": "{upadhmaniya}",
    "\u0900": "{inv-candrabindu}",
    "\u0970": "{abbr}",
    "\uA8FC": "{siddham}",
    "\uA8FB": "{headstroke}",
    "\u0971": "{high-dot}",
    "\u097D": "{glottal-stop}",
    "\u200D": "{zwj}",
    "\u200C": "{zwnj}",
}
_TAG_OTHER = {v: k for k, v in OTHER_TAGS.items()}

DIGIT_TAGS = {chr(0x0966 + i): f"{{{i}}}" for i in range(10)}
_TAG_TO_DIGIT = {v: k for k, v in DIGIT_TAGS.items()}
_ASCII_TO_DIGIT = {str(i): chr(0x0966 + i) for i in range(10)}
_DIGIT_TO_ASCII = {chr(0x0966 + i): str(i) for i in range(10)}

COMPOSED_INDEPENDENT = {
    ("अ", "\u093A"): "\u0973",
    ("ए", "\u0946"): "\u090E",
    ("ओ", "\u094A"): "\u0912",
}
DECOMPOSED_INDEPENDENT = {v: k for k, v in COMPOSED_INDEPENDENT.items()}

_TAG_RE = re.compile(r"\{[a-z0-9+\-]+\}")

_ISO_NUKTA_CONS = {
    "क": "q",
    "ख": "k\u035Fh",
    "ग": "\u0121",
    "ज": "z",
    "ड": "\u1E5B",
    "ढ": "\u1E5Bh",
    "फ": "f",
    "य": "y\u0307",
    "न": "\u1E49",
    "र": "\u1E5F",
    "ळ": "\u1E3B",
}
_ISO_KASHMIRI_VOWELS = {
    "\u0973": "\u1EA1",                 # ॳ ạ
    "\u0974": "\u1EA1\u0304",           # ॴ ạ̄
    "\u0976": "\u00FC",                 # ॶ ü
    "\u0977": "\u01D6",                 # ॷ ǖ
    "\u090E": "e",                      # ऎ
    "\u0912": "o",                      # ऒ
    "\u090D": "\u00EA",                 # ऍ ê
    "\u0911": "\u00F4",                 # ऑ ô
    "\u0975": "\u014F",                 # ॵ ŏ
    "\u0972": "\u00E6",                 # ॲ æ
}
_ISO_KASHMIRI_SIGNS = {
    "\u093A": "\u1EA1",
    "\u093B": "\u1EA1\u0304",
    "\u0956": "\u00FC",
    "\u0957": "\u01D6",
    "\u0946": "e",
    "\u094A": "o",
    "\u0945": "\u00EA",
    "\u0949": "\u00F4",
    "\u094F": "\u014F",
}


def _decompose_dev_nuktas(text):
    out = []
    for ch in text:
        base = _D.NUKTA_DECOMPOSITIONS.get(ord(ch))
        out.append(ch if base is None else chr(base) + NUKTA)
    return "".join(out)


@dataclass
class Scheme:
    name: str
    cons: dict                  # Devanagari consonant -> bare roman
    vowels: dict                # Devanagari independent vowel -> roman
    marks: dict                 # Devanagari mark/punctuation -> roman
    hiatus: str                 # separator written when needed
    case_sensitive: bool
    aliases: dict = field(default_factory=dict)
    hiatus_in: tuple = ()
    nukta_cons: dict = field(default_factory=dict)      # base Devanagari C (for C+NUKTA) -> roman
    kashmiri_vowels: dict = field(default_factory=dict) # extra indep vowel -> roman
    kashmiri_signs: dict = field(default_factory=dict)  # dependent ksign -> roman
    virama_marker: str = ""                             # optional explicit virama token (e.g. ITRANS '.h')

    def __post_init__(self):
        self.tokens = {}
        norm = (lambda s: s) if self.case_sensitive else (lambda s: s.lower())
        self._norm = norm
        nfc = lambda s: unicodedata.normalize("NFC", s)

        for d, r in self.cons.items():
            self.tokens[norm(nfc(r))] = ("cons", d, None)
        for d, r in self.nukta_cons.items():
            self.tokens[norm(nfc(r))] = ("cons", d + NUKTA, None)
        for d, r in self.vowels.items():
            self.tokens[norm(nfc(r))] = ("vowel", d, VOWEL_SIGN_OF[d])
        for d, r in self.kashmiri_signs.items():
            # Map ksign both as dependent sign and (via kashmiri_vowels) as indep vowel
            indep = next((k for k, v in self.kashmiri_vowels.items() if v == r), None)
            self.tokens[norm(nfc(r))] = ("vowel", indep or d, d)
        for d, r in self.kashmiri_vowels.items():
            if norm(nfc(r)) not in self.tokens:
                self.tokens[norm(nfc(r))] = ("vowel", d, None)
        for d, r in self.marks.items():
            self.tokens[norm(nfc(r))] = ("mark", d, None)
        for r, d in self.aliases.items():
            key = norm(nfc(r))
            if d in VOWEL_SIGN_OF:
                self.tokens[key] = ("vowel", d, VOWEL_SIGN_OF[d])
            elif d in self.cons or len(d) > 1:
                self.tokens[key] = ("cons", d, None)
            else:
                self.tokens[key] = ("mark", d, None)

        # Keep base+sign reverse lookup cleanly for scheme-native Kashmiri signs
        self.ksign_to_roman = {d: nfc(r) for d, r in self.kashmiri_signs.items()}
        self.kvowel_to_roman = {d: nfc(r) for d, r in self.kashmiri_vowels.items()}
        self.nukta_to_roman = {d: nfc(r) for d, r in self.nukta_cons.items()}

        self.maxlen = max(len(k) for k in self.tokens)
        self.barriers = {self.hiatus, *self.hiatus_in}

    # ------------------------------------------------------------ parsing
    def _match_tag(self, text, i):
        m = _TAG_RE.match(text, i)
        if not m:
            return None
        tag = m.group(0)
        end = m.end()
        if tag == NUKTA_TAG:
            return (tag, "nukta", NUKTA, None), end
        if tag == "{avagraha}":
            return (tag, "mark", "ऽ", None), end
        if tag in _TAG_TO_SIGN:
            return (tag, "ksign", _TAG_TO_SIGN[tag], None), end
        if tag in _PSIGN_TO_SIGN:
            return (tag, "psign", _PSIGN_TO_SIGN[tag], None), end
        if tag in _TAG_TO_EXTRA_CONS:
            return (tag, "cons", _TAG_TO_EXTRA_CONS[tag], None), end
        if tag in _TAG_TO_EXTRA_INDEP:
            return (tag, "mark", _TAG_TO_EXTRA_INDEP[tag], None), end
        if tag in _TAG_OTHER:
            return (tag, "mark", _TAG_OTHER[tag], None), end
        if tag in _TAG_TO_DIGIT:
            return (tag, "mark", _TAG_TO_DIGIT[tag], None), end
        return None

    def tokenize(self, text, *, digits="tagged", avagraha_style="ascii"):
        """-> list of (roman_text, kind, payload1, payload2)."""
        out, i, n = [], 0, len(text)
        while i < n:
            ch = text[i]
            if ch == JOIN:
                out.append((JOIN, "join", None, None))
                i += 1
                continue
            if ch == "{":
                matched_tag = self._match_tag(text, i)
                if matched_tag is not None:
                    tok, i = matched_tag
                    out.append(tok)
                    continue
            matched = False
            for b in sorted(self.barriers, key=len, reverse=True):
                if text.startswith(b, i):
                    out.append((b, "barrier", None, None))
                    i += len(b)
                    matched = True
                    break
            if matched:
                continue
            if ch == NUKTA:
                out.append((ch, "nukta", NUKTA, None))
                i += 1
                continue
            if avagraha_style == "typographic" and ch == "'":
                out.append((ch, "raw", ch, None))
                i += 1
                continue
            if avagraha_style == "typographic" and ch == "\u2019":
                out.append((ch, "mark", "ऽ", None))
                i += 1
                continue
            if digits == "native" and ch in _ASCII_TO_DIGIT:
                out.append((ch, "mark", _ASCII_TO_DIGIT[ch], None))
                i += 1
                continue
            if self.virama_marker and text.startswith(self.virama_marker, i):
                out.append((self.virama_marker, "explicit_virama", None, None))
                i += len(self.virama_marker)
                continue
            for ln in range(min(self.maxlen, n - i), 0, -1):
                piece = text[i:i + ln]
                tok = self.tokens.get(self._norm(piece))
                if tok:
                    out.append((piece, tok[0], tok[1], tok[2]))
                    i += ln
                    break
            else:
                out.append((ch, "raw", ch, None))
                i += 1
        return out

    def to_devanagari(self, text, *, digits="tagged", avagraha_style="ascii"):
        toks = self.tokenize(
            unicodedata.normalize("NFC", text),
            digits=digits,
            avagraha_style=avagraha_style,
        )
        out, i, n = [], 0, len(toks)
        while i < n:
            _, kind, dev, _sign = toks[i]
            if kind == "cons":
                out.append(dev)
                i += 1
                if i < n and toks[i][1] == "nukta":
                    out.append(NUKTA)
                    i += 1
                while i < n and toks[i][1] == "join":
                    i += 1
                if i < n and toks[i][1] == "explicit_virama":
                    out.append(VIRAMA)
                    i += 1
                elif i < n and toks[i][1] == "vowel" and toks[i][3] is not None:
                    out.append(toks[i][3])
                    i += 1
                    while i < n and toks[i][1] == "psign":
                        out.append(toks[i][2])
                        i += 1
                elif i < n and toks[i][1] == "ksign":
                    out.append(toks[i][2])
                    i += 1
                    while i < n and toks[i][1] == "psign":
                        out.append(toks[i][2])
                        i += 1
                else:
                    out.append(VIRAMA)
            elif kind == "vowel":
                i += 1
                if i < n and toks[i][1] == "ksign":
                    out.append(COMPOSED_INDEPENDENT.get((dev, toks[i][2]), dev + toks[i][2]))
                    i += 1
                else:
                    out.append(dev)
            elif kind in ("barrier", "join", "explicit_virama"):
                i += 1
            elif kind == "psign":
                out.append(dev)
                i += 1
            else:
                out.append(dev)
                i += 1
        return unicodedata.normalize("NFC", "".join(out))

    # ------------------------------------------------------------ writing
    def _nukta_out(self, nukta_style):
        if nukta_style == "marker":
            return NUKTA
        return NUKTA_TAG

    def _units(self, dev, *, nukta_style="auto", digits="tagged", avagraha_style="ascii"):
        """Devanagari text -> list of (roman string, unit kind, is_raw_script, char_offset)."""
        units, i, n = [], 0, len(dev)
        use_iso_nukta = nukta_style == "iso" or (nukta_style == "auto" and bool(self.nukta_to_roman))
        while i < n:
            start_i = i
            ch = dev[i]
            if ch in self.cons or ch in EXTRA_CONS_TAGS:
                base_r = self.cons[ch] if ch in self.cons else EXTRA_CONS_TAGS[ch]
                has_nukta = (i + 1 < n and dev[i + 1] == NUKTA)
                if has_nukta and use_iso_nukta and ch in self.nukta_to_roman:
                    units.append((self.nukta_to_roman[ch], "cons", False, start_i))
                    i += 2
                else:
                    units.append((base_r, "cons", False, start_i))
                    i += 1
                    if has_nukta:
                        units.append((self._nukta_out(nukta_style), "nukta", False, start_i + 1))
                        i += 1

                sign_i = i
                if i < n and dev[i] in SIGN_TO_INDEP:
                    rv = self.vowels[SIGN_TO_INDEP[dev[i]]]
                    units.append((rv, "sign", False, sign_i))
                    i += 1
                elif i < n and dev[i] in ALL_SIGN_TAGS:
                    sign_ch = dev[i]
                    if sign_ch in self.ksign_to_roman:
                        units.append((self.ksign_to_roman[sign_ch], "sign", False, sign_i))
                    else:
                        units.append((ALL_SIGN_TAGS[sign_ch], "sign", False, sign_i))
                    i += 1
                    # Historical compound Prishthamatra E + following vowel sign
                    if sign_ch == "\u094E":
                        while i < n and dev[i] in _SIGN_TO_PSIGN:
                            units.append((_SIGN_TO_PSIGN[dev[i]], "psign", False, i))
                            i += 1
                elif i < n and dev[i] == VIRAMA:
                    units.append(("", "virama", False, sign_i))
                    i += 1
                else:
                    units.append((self.vowels["अ"], "inherent", False, start_i))
            elif ch in self.kvowel_to_roman:
                units.append((self.kvowel_to_roman[ch], "indep", False, start_i))
                i += 1
                if i < n and dev[i] in ALL_SIGN_TAGS:
                    units.append((ALL_SIGN_TAGS[dev[i]], "ksign", False, i))
                    i += 1
            elif ch in DECOMPOSED_INDEPENDENT:
                base, sign = DECOMPOSED_INDEPENDENT[ch]
                units.append((self.vowels[base], "indep", False, start_i))
                units.append((ALL_SIGN_TAGS[sign], "ksign", False, start_i))
                i += 1
            elif ch in self.vowels:
                units.append((self.vowels[ch], "indep", False, start_i))
                i += 1
                if i < n and dev[i] in ALL_SIGN_TAGS:
                    units.append((ALL_SIGN_TAGS[dev[i]], "ksign", False, i))
                    i += 1
            elif ch in EXTRA_INDEP_TAGS:
                units.append((EXTRA_INDEP_TAGS[ch], "indep", False, start_i))
                i += 1
            elif ch in DIGIT_TAGS:
                units.append((_DIGIT_TO_ASCII[ch] if digits == "ascii" else DIGIT_TAGS[ch], "mark", False, start_i))
                i += 1
            elif ch == "ऽ":
                if avagraha_style == "typographic":
                    units.append(("\u2019", "mark", False, start_i))
                elif self.marks.get("ऽ") == "'":
                    units.append(("'", "mark", False, start_i))
                else:
                    units.append((self.marks["ऽ"], "mark", False, start_i))
                i += 1
            elif ch in self.marks:
                units.append((self.marks[ch], "mark", False, start_i))
                i += 1
            elif ch in OTHER_TAGS:
                units.append((OTHER_TAGS[ch], "mark", False, start_i))
                i += 1
            else:
                units.append((ch, "raw", True, start_i))
                i += 1
        return units

    def from_devanagari(self, dev, *, nukta_style="auto", digits="tagged",
                        avagraha_style="ascii", mode="lossless", reading_lang="sanskrit",
                        on_unmapped=None):
        if mode not in ("lossless", "readable"):
            raise ValueError("mode must be 'lossless' or 'readable'")
        if mode == "readable":
            return _readable_from_devanagari(
                dev, self, reading_lang=reading_lang,
                digits="ascii" if digits == "tagged" else digits,
                avagraha_style=avagraha_style,
                on_unmapped=on_unmapped,
            )

        # Normalize input to NFC first so non-canonical virama+nukta (e.g. क़्अ)
        # reorders cleanly before decomposing precomposed nukta letters.
        dev = _decompose_dev_nuktas(unicodedata.normalize("NFC", dev))
        pieces, prev_bare = [], False
        for r, kind, is_raw, char_i in self._units(
            dev, nukta_style=nukta_style, digits=digits, avagraha_style=avagraha_style
        ):
            if is_raw and on_unmapped is not None:
                on_unmapped(char_i, r)
            if kind == "virama":
                prev_bare = True
                continue
            if prev_bare and kind == "indep":
                pieces.append([self.hiatus, "sep"])
            pieces.append([r, kind])
            prev_bare = False

        # Re-tokenise our own output; insert scheme hiatus (or JOIN before vowel signs)
        # wherever adjacent pieces would merge into another token.
        tok_digits = "native" if digits == "native" else "tagged"
        for _ in range(len(pieces) + 5):
            text = "".join(p[0] for p in pieces)
            par, pos = set(), 0
            for t in self.tokenize(text, digits=tok_digits, avagraha_style=avagraha_style):
                pos += len(t[0])
                par.add(pos)
            pos, missing = 0, None
            for idx, (p, _k) in enumerate(pieces):
                pos += len(p)
                if p != "" and pos < len(text) and pos not in par:
                    missing = idx + 1
                    break
            if missing is None:
                break
            nxt = pieces[missing][1]
            sep = JOIN if nxt in ("sign", "ksign", "psign", "inherent") else self.hiatus
            pieces.insert(missing, [sep, "sep"])
        return unicodedata.normalize("NFC", "".join(p[0] for p in pieces))


# ------------------------------------------------------------ readable mode
_READABLE_PRISHTHA = {"ा": "o", "े": "ai", "ो": "au"}
_READABLE_KASHMIRI = {
    "\u093A": "\u1EA1", "\u093B": "\u1EA1\u0304",
    "\u0956": "\u00FC", "\u0957": "\u01D6",
    "\u0946": "e", "\u094A": "o",
    "\u0945": "\u00F4", "\u0949": "\u00F4\u0304",
    "\u094F": "\u00F4",
}
_READABLE_INDEP_KASHMIRI = {
    "\u0973": "\u1EA1", "\u0974": "\u1EA1\u0304",
    "\u0976": "\u00FC", "\u0977": "\u01D6",
    "\u090E": "e", "\u0912": "o",
    "\u090D": "\u00EA", "\u0911": "\u00F4\u0304",
    "\u0975": "\u00F4", "\u0972": "\u00E6",
}
_READABLE_MARKS = {
    "ं": "ṃ", "ः": "ḥ", "ँ": "m\u0310", "ऽ": "'", "।": "|", "॥": "||",
    "\u0950": "om\u0310", "\u0900": "m\u0310", "\u0970": ".", "\uA8FC": "", "\uA8FB": "",
    "\u200D": "", "\u200C": "",
}
_KASHMIRI_NUKTA_READABLE = {**_ISO_NUKTA_CONS, "च": "ts", "छ": "tsh", "श": "zh"}
_WORD_RE = re.compile(r"([\u0900-\u097F\uA8E0-\uA8FF\u1CD0-\u1CFF\u11B00-\u11B5F]+)")


def _parse_readable_word(word, scheme, reading_lang):
    """Parse one Devanagari word into syllable dicts for readable rendering."""
    nukta_map = _KASHMIRI_NUKTA_READABLE if reading_lang == "kashmiri" else _ISO_NUKTA_CONS
    syls, i, n = [], 0, len(word)
    while i < n:
        ch = word[i]
        if ch in scheme.cons:
            has_nukta = (i + 1 < n and word[i + 1] == NUKTA)
            if has_nukta and ch in nukta_map:
                c_rom = nukta_map[ch]
                i += 2
            else:
                c_rom = scheme.cons[ch]
                i += 1
                if has_nukta:
                    i += 1
            if i < n and word[i] == "\u094E":
                i += 1
                if i < n and word[i] in _READABLE_PRISHTHA:
                    v_rom = _READABLE_PRISHTHA[word[i]]
                    i += 1
                else:
                    v_rom = "e"
                syls.append({"kind": "cv", "c": c_rom, "dev_c": ch, "v": v_rom, "inherent": False, "bare": False})
            elif i < n and word[i] in SIGN_TO_INDEP:
                v_ch = SIGN_TO_INDEP[word[i]]
                v_rom = "ē" if (reading_lang == "kashmiri" and v_ch == "ए") else (
                    "ō" if (reading_lang == "kashmiri" and v_ch == "ओ") else scheme.vowels[v_ch]
                )
                i += 1
                syls.append({"kind": "cv", "c": c_rom, "dev_c": ch, "v": v_rom, "inherent": False, "bare": False})
            elif i < n and word[i] in _READABLE_KASHMIRI:
                v_rom = _READABLE_KASHMIRI[word[i]]
                i += 1
                syls.append({"kind": "cv", "c": c_rom, "dev_c": ch, "v": v_rom, "inherent": False, "bare": False})
            elif i < n and word[i] == VIRAMA:
                i += 1
                syls.append({"kind": "cv", "c": c_rom, "dev_c": ch, "v": "", "inherent": False, "bare": True})
            else:
                syls.append({"kind": "cv", "c": c_rom, "dev_c": ch, "v": scheme.vowels["अ"], "inherent": True, "bare": False})
        elif ch in _READABLE_INDEP_KASHMIRI:
            syls.append({"kind": "v", "v": _READABLE_INDEP_KASHMIRI[ch]})
            i += 1
        elif ch in DECOMPOSED_INDEPENDENT:
            _, s = DECOMPOSED_INDEPENDENT[ch]
            syls.append({"kind": "v", "v": _READABLE_KASHMIRI.get(s, scheme.vowels[DECOMPOSED_INDEPENDENT[ch][0]])})
            i += 1
        elif ch in scheme.vowels:
            v_rom = "ē" if (reading_lang == "kashmiri" and ch == "ए") else (
                "ō" if (reading_lang == "kashmiri" and ch == "ओ") else scheme.vowels[ch]
            )
            syls.append({"kind": "v", "v": v_rom})
            i += 1
        elif ch in _DIGIT_TO_ASCII:
            syls.append({"kind": "other", "t": _DIGIT_TO_ASCII[ch]})
            i += 1
        elif ch in _READABLE_MARKS:
            syls.append({"kind": "other", "t": _READABLE_MARKS[ch]})
            i += 1
        else:
            syls.append({"kind": "other", "t": ch, "raw": True})
            i += 1
    return syls


def _readable_from_devanagari(dev, scheme, *, reading_lang="sanskrit", digits="ascii",
                              avagraha_style="ascii", on_unmapped=None):
    if reading_lang not in ("sanskrit", "hindi", "kashmiri"):
        raise ValueError("reading_lang must be 'sanskrit', 'hindi', or 'kashmiri'")
    dev = _decompose_dev_nuktas(unicodedata.normalize("NFC", dev))

    parts = []
    for chunk in _WORD_RE.split(dev):
        if not chunk:
            continue
        if not _WORD_RE.fullmatch(chunk):
            # Preserve punctuation/spaces cleanly; map avagraha or digits outside words too
            out_chunk = []
            for ch in chunk:
                if ch in _DIGIT_TO_ASCII and digits == "ascii":
                    out_chunk.append(_DIGIT_TO_ASCII[ch])
                elif ch in ("\u200D", "\u200C"):
                    continue
                elif ch in _READABLE_MARKS:
                    out_chunk.append("'" if ch == "ऽ" and avagraha_style == "ascii" else (
                        "\u2019" if ch == "ऽ" else _READABLE_MARKS[ch]
                    ))
                else:
                    out_chunk.append(ch)
            parts.append("".join(out_chunk))
            continue

        syls = _parse_readable_word(chunk, scheme, reading_lang)
        # Kashmiri final/cluster palatalization: ... + bare C + bare य -> Cʲ
        if reading_lang == "kashmiri":
            m = len(syls)
            idx = 0
            new_syls = []
            while idx < m:
                cur = syls[idx]
                nxt = syls[idx + 1] if idx + 1 < m else None
                if (cur["kind"] == "cv" and cur["bare"]
                        and nxt and nxt["kind"] == "cv" and nxt["dev_c"] == "य" and nxt["bare"]
                        and (idx + 2 == m or syls[idx + 2]["kind"] == "other")):
                    new_syls.append({**cur, "c": cur["c"] + "\u02B2"})
                    idx += 2
                else:
                    new_syls.append(cur)
                    idx += 1
            syls = new_syls

        # Schwa deletion for Hindi and Kashmiri
        cv_count = sum(1 for s in syls if s["kind"] in ("cv", "v"))
        if reading_lang in ("hindi", "kashmiri") and cv_count >= 2:
            last_cv = max(i for i, s in enumerate(syls) if s["kind"] in ("cv", "v"))
            s_last = syls[last_cv]
            prev_s = syls[last_cv - 1] if last_cv > 0 else None
            keep_final = (
                (prev_s and prev_s["kind"] == "cv" and prev_s["bare"])  # cluster like indra
                or (s_last.get("dev_c") == "य" and prev_s and prev_s.get("v") in ("i", "ī", "u", "ū"))
            )
            if s_last["kind"] == "cv" and s_last["inherent"] and not keep_final:
                s_last["v"] = ""
                s_last["inherent"] = False

            if reading_lang == "hindi":
                # Medial syncope: V + C_inherent + C_vowel (where C is not preceded by bare C)
                for i in range(1, last_cv):
                    cur, prv, nxt = syls[i], syls[i - 1], syls[i + 1]
                    if (cur["kind"] == "cv" and cur["inherent"]
                            and prv["kind"] in ("cv", "v") and not prv.get("bare") and prv.get("v")
                            and nxt["kind"] == "cv" and not nxt["bare"] and nxt.get("v")):
                        cur["v"] = ""
                        cur["inherent"] = False

        rendered = []
        for s in syls:
            if s["kind"] == "cv":
                rendered.append(s["c"] + s["v"])
            elif s["kind"] == "v":
                rendered.append(s["v"])
            else:
                if s.get("raw") and on_unmapped is not None:
                    on_unmapped(0, s["t"])
                rendered.append(s["t"])
        parts.append("".join(rendered))

    return unicodedata.normalize("NFC", "".join(parts))


# ---------------------------------------------------------------- schemes
_CONS_ORDER = "क ख ग घ ङ च छ ज झ ञ ट ठ ड ढ ण त थ द ध न प फ ब भ म य र ल ळ व श ष स ह".split()
_VOW_ORDER = "अ आ इ ई उ ऊ ऋ ॠ ऌ ॡ ए ऐ ओ औ".split()


def _zip(order, romans):
    romans = romans.split()
    assert len(order) == len(romans), (len(order), len(romans))
    return dict(zip(order, romans))


IAST = Scheme(
    "iast",
    _zip(_CONS_ORDER, "k kh g gh ṅ c ch j jh ñ ṭ ṭh ḍ ḍh ṇ t th d dh n p ph b bh m y r l ḻ v ś ṣ s h"),
    _zip(_VOW_ORDER, "a ā i ī u ū ṛ ṝ ḷ ḹ e ai o au"),
    {"ं": "ṃ", "ः": "ḥ", "ँ": "m\u0310", "ऽ": "'", "।": "|", "॥": "||", "\u0950": "{om}"},
    hiatus="\u00B7", case_sensitive=False, hiatus_in=("_",),
    aliases={"~": "ँ", "n\u0310": "ँ", "\u1E41": "ं", "l\u0324": "ळ"},
)
ISO15919 = Scheme(
    "iso15919",
    _zip(_CONS_ORDER, "k kh g gh ṅ c ch j jh ñ ṭ ṭh ḍ ḍh ṇ t th d dh n p ph b bh m y r l ḷ v ś ṣ s h"),
    _zip(_VOW_ORDER, "a ā i ī u ū r\u0325 r\u0325\u0304 l\u0325 l\u0325\u0304 ē ai ō au"),
    {"ं": "ṁ", "ः": "ḥ", "ँ": "m\u0310", "ऽ": "'", "।": "|", "॥": "||", "\u0950": "{om}"},
    hiatus="\u00B7", case_sensitive=False, hiatus_in=("_",),
    aliases={"~": "ँ", "ṃ": "ं", "n\u0310": "ँ"},
    nukta_cons=_ISO_NUKTA_CONS,
    kashmiri_vowels=_ISO_KASHMIRI_VOWELS,
    kashmiri_signs=_ISO_KASHMIRI_SIGNS,
)
HK = Scheme(
    "hk",
    _zip(_CONS_ORDER, "k kh g gh G c ch j jh J T Th D Dh N t th d dh n p ph b bh m y r l L v z S s h"),
    _zip(_VOW_ORDER, "a A i I u U R RR lR lRR e ai o au"),
    {"ं": "M", "ः": "H", "ँ": "~", "ऽ": "'", "।": "|", "॥": "||", "\u0950": "OM"},
    hiatus="_", case_sensitive=True,
)
ITRANS = Scheme(
    "itrans",
    _zip(_CONS_ORDER, "k kh g gh ~N ch Ch j jh ~n T Th D Dh N t th d dh n p ph b bh m y r l L v sh Sh s h"),
    _zip(_VOW_ORDER, "a aa i ii u uu RRi RRI LLi LLI e ai o au"),
    {"ं": "M", "ः": "H", "ँ": ".N", "ऽ": ".a", "।": "|", "॥": "||", "\u0950": "OM"},
    hiatus="{}", case_sensitive=True, hiatus_in=("_",),
    aliases={
        "A": "आ", "I": "ई", "U": "ऊ", "R^i": "ऋ", "R^I": "ॠ", "L^i": "ऌ", "L^I": "ॡ",
        "chh": "छ", "w": "व", ".n": "ं", "shh": "ष",
        "N^": "ङ", "JN": "ज्ञ", "GY": "ज्ञ", "x": "क्ष", "AUM": "\u0950",
    },
    virama_marker=".h",
)
SCHEMES = {"iast": IAST, "iso15919": ISO15919, "hk": HK, "itrans": ITRANS}
