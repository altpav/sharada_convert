import pytest

from sharada_convert import suggest, SetLexicon, KashmiriLexicon, convert

TEST_TOP1, TEST_TOP5, NOLEX_TOP5 = 0.85, 0.93, 0.85   # regression floors (no-lexicon improved to 91.5%)


def test_vinayak_is_ranked_first_with_a_one_word_lexicon():
    top = suggest("Vinayak", lexicon=SetLexicon(["विनायक"]))[0]
    assert top.devanagari == "विनायक" and top.in_lexicon
    assert top.sharada == "𑆮𑆴𑆤𑆳𑆪𑆑"
    assert top.sharada == convert(top.devanagari, "devanagari", "sharada")


def test_without_any_lexicon_the_right_answer_is_reachable_but_not_reliably_first():
    # Honest expectation: no lexicon means correct-but-unranked for arbitrary vocabulary.
    assert "विनायक" in [c.devanagari for c in suggest("vinayak", top=8)]
    assert "गणेश" in [c.devanagari for c in suggest("ganesh", top=60)]
    assert suggest("ganesh")[0].devanagari != "गणेश"      # documents the limitation


def test_user_lexicon_promotes_a_community_spelling():
    assert suggest("kaul", lexicon=SetLexicon(["कौल"]))[0].devanagari == "कौल"


def test_set_lexicon_accepts_sharada_strings():
    top = suggest("kaul", lexicon=SetLexicon(["𑆑𑆿𑆬"]))[0]
    assert top.devanagari == "कौल" and top.sharada == "𑆑𑆿𑆬" and top.in_lexicon


def test_kashmiri_lexicon_and_phonology():
    assert suggest("kaul", lexicon=KashmiriLexicon())[0].devanagari == "कौल"
    assert "च़्रर" in [c.devanagari for c in suggest("tsrar", lang="kashmiri", top=5)]
    assert any(c.devanagari.startswith("ज़") for c in suggest("zabarwan", lang="kashmiri", top=3))
    assert "ललद्यद" in [c.devanagari for c in suggest("laldyad", lexicon=KashmiriLexicon(), top=5)]


def test_phonological_priors_for_vocalic_r_nasals_and_compounds():
    assert suggest("krishna")[0].devanagari == "कृष्ण"
    assert "ऋषि" in [c.devanagari for c in suggest("rishi", top=3)]
    assert any(c.devanagari in ("पंडित", "पण्डित") for c in suggest("pandit", top=5))
    assert "गुलमर्ग" in [c.devanagari for c in suggest("gulmarg", top=5)]
    assert "अनंतनाग" in [c.devanagari for c in suggest("anantnag", top=5)]
    assert "अमरनाथ" in [c.devanagari for c in suggest("amarnath", top=5)]
    assert "विनआयक" not in [c.devanagari for c in suggest("vināyak", top=5)]
    assert suggest("vināyak")[0].devanagari == "विनायक"
    assert suggest("kṛṣṇa")[0].devanagari == "कृष्ण"


def test_multi_word_phrases():
    res = suggest("lal ded", top=5)
    assert res and " " in res[0].devanagari and " " in res[0].sharada


def test_edge_inputs():
    assert suggest("") == [] and suggest("   ") == []
    assert all("2" in c.devanagari for c in suggest("ram2"))
    assert suggest("Vinayak") == suggest("vinayak") == suggest(" VINAYAK ")


def test_deterministic_and_bounded():
    a = suggest("lakshminarayana", top=5)
    assert a == suggest("lakshminarayana", top=5) and len(a) <= 5


def test_candidates_are_ranked_and_deduplicated():
    r = suggest("shanti", top=10)
    assert len({c.devanagari for c in r}) == len(r)
    assert [c.score for c in r] == sorted((c.score for c in r), reverse=True)


def _accuracy(lex):
    from gold_casual import TEST
    n = t1 = t5 = 0
    for inputs, accepted in TEST:
        for w in inputs:
            n += 1
            r = [c.devanagari for c in suggest(w, lexicon=lex, top=5)]
            t1 += bool(r) and r[0] in accepted
            t5 += any(x in accepted for x in r)
    return t1 / n, t5 / n


def test_held_out_accuracy_does_not_regress_without_lexicon():
    _, t5 = _accuracy(None)
    assert t5 >= NOLEX_TOP5


def test_held_out_accuracy_does_not_regress_with_hindi_lexicon():
    wf = pytest.importorskip("wordfreq")
    from sharada_convert import WordfreqLexicon
    t1, t5 = _accuracy(WordfreqLexicon())
    assert t1 >= TEST_TOP1 and t5 >= TEST_TOP5
