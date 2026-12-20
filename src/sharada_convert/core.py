"""Sharada <-> Devanagari <-> Roman (IAST, ISO 15919, HK, ITRANS) conversion.

Design rules
  * Unicode data first: default (`profile="strict"`) maps verified pairs 1:1.
  * Never guess silently: characters with no safe equivalent are preserved and
    reported (or raise in strict mode).
  * Opt-in orthography profiles (`kashmiri_2009`, `kashmiri_2002`) and readable
    modes (`mode="readable"`) live cleanly alongside the lossless core.
  * Output is NFC (Sharada marks have canonical combining classes: nukta=7,
    virama=9, so NFC reorders them canonically).
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

from . import _data as D
from .roman import SCHEMES as _ROMAN


class UnmappedCharacterError(ValueError):
    """Raised in strict mode when a character has no safe equivalent."""


@dataclass
class Report:
    warnings: list = field(default_factory=list)  # (kind, index, char, note)

    def add(self, kind, index, ch, note):
        self.warnings.append((kind, index, ch, note))


_DEV2SHR = {chr(d): chr(s) for d, s in D.DEV2SHR_PAIRS}
_SHR2DEV = {v: k for k, v in _DEV2SHR.items()}
_SHR2DEV[chr(D.OM_SHARADA_DISCOURAGED)] = chr(D.OM_DEV)

_SHA_NUKTA_SHR = "\U000111AF\U000111CA"
_ZHA_DEV = "\u0979"

_LEGACY_RE = re.compile(
    r"[\U00011183-\U000111B2]\U000111CA?[\U000111B3-\U000111BF\U000111CE]*[\U000111CB\U000111CC]+"
)
_UPGRADE_RE = re.compile(
    r"([\U00011191-\U000111B2]\U000111CA?)([\U000111B3\U000111B6\U000111B7]?)([\U000111CB\U000111CC])"
)


def _in_ranges(cp, ranges):
    return any(lo <= cp <= hi for lo, hi in ranges)


def _check(text):
    if not isinstance(text, str):
        raise TypeError(f"expected str, got {type(text).__name__}")


def _resolve_profile(profile):
    p = profile.lower()
    if p == "kashmiri":
        return "kashmiri_2009"
    if p not in D.PROFILES:
        raise ValueError(f"profile must be among {D.PROFILES}")
    return p


def _unmapped(strict, report, i, ch, note, *, kind="unmapped"):
    if strict:
        raise UnmappedCharacterError(f"U+{ord(ch):04X} at {i}: {note}")
    if report is not None:
        report.add(kind, i, ch, note)


def _dev_profile_maps(profile):
    if profile == "strict":
        return D.KASHMIRI_INDEPENDENT, {}
    indep = dict(D.KASHMIRI_PROFILE_BASE_INDEPENDENT)
    signs = {}
    if profile == "kashmiri_2009":
        indep.update({k: v for k, v in D.KASHMIRI_2009_EXTRA_DEV2SHR.items() if k == 0x0975})
        signs = {0x094F: D.KASHMIRI_2009_EXTRA_DEV2SHR[0x094F]}
    elif profile == "kashmiri_2002":
        indep.update(D.KASHMIRI_2002_EXTRA_DEV2SHR)
    return indep, signs


def _shr_profile_maps(profile):
    if profile == "strict":
        return {v: chr(k) for k, v in D.KASHMIRI_INDEPENDENT.items()}, {}
    seq2dev = {v: chr(k) for k, v in D.KASHMIRI_PROFILE_BASE_INDEPENDENT.items()}
    char2dev = {}
    if profile == "kashmiri_2009":
        seq2dev["\U00011183\U00011B66"] = D.KASHMIRI_2009_EXTRA_SHR2DEV["\U00011183\U00011B66"]
        char2dev["\U00011B66"] = D.KASHMIRI_2009_EXTRA_SHR2DEV["\U00011B66"]
    elif profile == "kashmiri_2002":
        seq2dev["\U00011183\U00011B66"] = D.KASHMIRI_2002_EXTRA_SHR2DEV["\U00011183\U00011B66"]
    return seq2dev, char2dev


def devanagari_to_sharada(text, *, strict=False, report=None, profile="strict",
                          sha_nukta_as_zha=False):
    _check(text)
    prof = _resolve_profile(profile)
    indep_map, extra_signs = _dev_profile_maps(prof)
    out = []
    # Walk the caller's original string so warning indices always match caller offsets.
    for i, ch in enumerate(text):
        cp = ord(ch)
        if cp in D.NUKTA_DECOMPOSITIONS:
            base_shr = _DEV2SHR[chr(D.NUKTA_DECOMPOSITIONS[cp])]
            out.append(base_shr + "\U000111CA")
        elif cp == D.OM_DEV:
            out.append(D.OM_SHARADA_SEQUENCE)
        elif sha_nukta_as_zha and ch == _ZHA_DEV:
            out.append(_SHA_NUKTA_SHR)
        elif cp in indep_map:
            out.append(indep_map[cp])
        elif cp in extra_signs:
            out.append(extra_signs[cp])
        elif prof == "kashmiri_2009" and cp in (0x0945, 0x0972):
            if cp == 0x0945:
                _unmapped(strict, report, i, ch,
                          "CANDRA E and AW both map to U+11B66 in kashmiri_2009; round-trip returns AW",
                          kind="lossy")
                out.append(_DEV2SHR[ch])
            else:
                _unmapped(strict, report, i, ch,
                          "CANDRA A is a 2002/Hindi letter without a distinct 2009 Kashmiri mapping; preserved")
                out.append(ch)
        elif ch in _DEV2SHR:
            out.append(_DEV2SHR[ch])
        elif cp in D.KASHMIRI_2009_EXTRA_SIGNS:
            _unmapped(strict, report, i, ch,
                      f"DEVANAGARI {D.KASHMIRI_2009_EXTRA_SIGNS[cp]} (2009 Kashmiri orthography) "
                      "has no 1:1 Sharada code point; use profile='kashmiri_2009' or preserved")
            out.append(ch)
        elif cp in D.AMBIGUOUS_DEVANAGARI_INDEPENDENT:
            _unmapped(strict, report, i, ch,
                      "Sharada spelling of DEVANAGARI " + D.AMBIGUOUS_DEVANAGARI_INDEPENDENT[cp]
                      + " is unresolved; preserved")
            out.append(ch)
        elif cp in D.EXTRA_DEVANAGARI_VOWEL_SIGNS:
            _unmapped(strict, report, i, ch,
                      f"DEVANAGARI {D.EXTRA_DEVANAGARI_VOWEL_SIGNS[cp]} has no Sharada equivalent; preserved")
            out.append(ch)
        elif _in_ranges(cp, D.DEVANAGARI_RANGES) and cp not in D.VEDIC_NEUTRAL:
            _unmapped(strict, report, i, ch, "no Sharada equivalent; preserved")
            out.append(ch)
        else:
            out.append(ch)
    return unicodedata.normalize("NFC", "".join(out))


def sharada_to_devanagari(text, *, strict=False, report=None, compose_kashmiri=True,
                          om_sequence_is_om=True, profile="strict", sha_nukta_as_zha=False):
    _check(text)
    prof = _resolve_profile(profile)
    seq2dev, char2dev = _shr_profile_maps(prof)
    out = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        cp = ord(ch)
        pair = text[i:i + 2]
        if om_sequence_is_om and pair == D.OM_SHARADA_SEQUENCE:
            # The Unicode chart recommends O + CANDRABINDU as THE spelling of OM
            out.append(chr(D.OM_DEV))
            i += 2
            continue
        if sha_nukta_as_zha and pair == _SHA_NUKTA_SHR:
            out.append(_ZHA_DEV)
            i += 2
            continue
        if compose_kashmiri and pair in seq2dev:
            out.append(seq2dev[pair])
            i += 2
            continue
        if ch in char2dev:
            out.append(char2dev[ch])
        elif ch in _SHR2DEV:
            out.append(_SHR2DEV[ch])
        elif _in_ranges(cp, D.SHARADA_RANGES):
            note = D.SHARADA_WITHOUT_DEVANAGARI.get(cp, "unassigned or unmapped")
            _unmapped(strict, report, i, ch, f"SHARADA {note} has no Devanagari equivalent; preserved")
            out.append(ch)
        else:
            out.append(ch)
        i += 1
    return unicodedata.normalize("NFC", "".join(out))


# --------------------------- Roman layer ----------------------------------
def roman_to_devanagari(text, scheme="iast", *, digits="tagged", avagraha_style="ascii"):
    _check(text)
    return _ROMAN[scheme.lower()].to_devanagari(
        text, digits=digits, avagraha_style=avagraha_style
    )


def devanagari_to_roman(text, scheme="iast", *, strict=False, report=None,
                        nukta_style="auto", digits="tagged", avagraha_style="ascii",
                        mode="lossless", reading_lang="sanskrit", warn_sharada=True):
    _check(text)

    def _on_unmapped(idx, ch):
        cp = ord(ch)
        if _in_ranges(cp, D.DEVANAGARI_RANGES) and cp not in D.VEDIC_NEUTRAL:
            _unmapped(strict, report, idx, ch, "no Roman equivalent; preserved")
        elif warn_sharada and _in_ranges(cp, D.SHARADA_RANGES):
            note = D.SHARADA_WITHOUT_DEVANAGARI.get(cp, "unassigned or unmapped")
            _unmapped(strict, report, idx, ch, f"SHARADA {note} has no Roman equivalent; preserved")

    return _ROMAN[scheme.lower()].from_devanagari(
        text,
        nukta_style=nukta_style,
        digits=digits,
        avagraha_style=avagraha_style,
        mode=mode,
        reading_lang=reading_lang,
        on_unmapped=_on_unmapped if (strict or report is not None) else None,
    )


# ----------------------------- public API ---------------------------------
SCHEMES = ("devanagari", "sharada", *_ROMAN)
PROFILES = D.PROFILES


def convert(text, src, dst, *, strict=False, report=None, om_sequence_is_om=True,
            profile="strict", sha_nukta_as_zha=False, mode="lossless",
            reading_lang="sanskrit", digits="tagged", nukta_style="auto",
            avagraha_style="ascii"):
    """Convert between 'devanagari', 'sharada' and Roman schemes ('iast', 'iso15919', 'hk', 'itrans')."""
    src, dst = src.lower(), dst.lower()
    if src not in SCHEMES or dst not in SCHEMES:
        raise ValueError(f"schemes must be among {SCHEMES}")
    _check(text)
    prof = _resolve_profile(profile)
    if src == dst:
        return unicodedata.normalize("NFC", text)
    if src == "devanagari" and dst == "sharada":
        return devanagari_to_sharada(
            text, strict=strict, report=report, profile=prof,
            sha_nukta_as_zha=sha_nukta_as_zha,
        )
    if src == "sharada" and dst == "devanagari":
        return sharada_to_devanagari(
            text, strict=strict, report=report, om_sequence_is_om=om_sequence_is_om,
            profile=prof, sha_nukta_as_zha=sha_nukta_as_zha,
        )
    if src in _ROMAN:
        dev = roman_to_devanagari(text, src, digits=digits, avagraha_style=avagraha_style)
        return dev if dst == "devanagari" else devanagari_to_sharada(
            dev, strict=strict, report=report, profile=prof,
            sha_nukta_as_zha=sha_nukta_as_zha,
        )
    # dst in _ROMAN
    if src == "devanagari":
        dev = text
        warn_sharada = True
    else:
        dev = sharada_to_devanagari(
            text, strict=strict, report=report,
            compose_kashmiri=(prof != "strict"),
            om_sequence_is_om=om_sequence_is_om,
            profile=prof,
            sha_nukta_as_zha=sha_nukta_as_zha,
        )
        warn_sharada = False
    return devanagari_to_roman(
        dev, dst, strict=strict, report=report,
        nukta_style=nukta_style, digits=digits, avagraha_style=avagraha_style,
        mode=mode, reading_lang=reading_lang, warn_sharada=warn_sharada,
    )


def convert_with_report(text, src, dst, *, strict=False, om_sequence_is_om=True,
                        profile="strict", sha_nukta_as_zha=False, mode="lossless",
                        reading_lang="sanskrit", digits="tagged", nukta_style="auto",
                        avagraha_style="ascii"):
    rep = Report()
    out = convert(
        text, src, dst, strict=strict, report=rep,
        om_sequence_is_om=om_sequence_is_om, profile=profile,
        sha_nukta_as_zha=sha_nukta_as_zha, mode=mode,
        reading_lang=reading_lang, digits=digits,
        nukta_style=nukta_style, avagraha_style=avagraha_style,
    )
    return out, rep.warnings


def find_legacy_kashmiri_candidates(text):
    """Return (index, sequence) for places that MAY be pre-Unicode-17 Kashmiri
    workarounds (letter + optional nukta + optional vowel signs + U+111CB/U+111CC).

    These are only candidates: U+111CB/U+111CC have genuine uses of their own,
    so they are never rewritten automatically."""
    _check(text)
    return [(m.start(), m.group(0)) for m in _LEGACY_RE.finditer(text)]


def upgrade_legacy_kashmiri(text):
    """Explicit opt-in preview/migration helper for pre-Unicode-17 Kashmiri
    Sharada workarounds (e.g. Aksharamukha 2.3 output -> U+11B60..U+11B63).

    Returns (upgraded_text, changes) where each change is
    (index, old_sequence, new_sequence, note). Review before accepting, because
    U+111CB/U+111CC also have legitimate non-Kashmiri manuscript uses."""
    _check(text)
    changes = []

    def _repl(m):
        base, pre_sign, mark = m.group(1), m.group(2), m.group(3)
        if mark == "\U000111CB":
            if pre_sign == "\U000111B3":
                new_sign, name = "\U00011B61", "OOE"
            elif not pre_sign:
                new_sign, name = "\U00011B60", "OE"
            else:
                return m.group(0)
        else:  # \U000111CC
            if pre_sign == "\U000111B7":
                new_sign, name = "\U00011B63", "UUE"
            elif pre_sign in ("", "\U000111B6"):
                new_sign, name = "\U00011B62", "UE"
            else:
                return m.group(0)
        repl = base + new_sign
        changes.append((m.start(), m.group(0), repl, f"legacy workaround -> SHARADA VOWEL SIGN {name}"))
        return repl

    upgraded = _UPGRADE_RE.sub(_repl, text)
    return upgraded, changes
