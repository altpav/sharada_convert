"""Measure casual-Roman suggestion accuracy. Usage: PYTHONPATH=src:tests python3 tools/eval_casual.py"""
import sys
from sharada_convert.casual import suggest, KashmiriLexicon
from gold_casual import DEV, TEST


def evaluate(gold, lexicon, label):
    n = top1 = top3 = top5 = 0
    misses = []
    for inputs, accepted in gold:
        for w in inputs:
            n += 1
            ranked = [c.devanagari for c in suggest(w, lexicon=lexicon, top=5)]
            if ranked[:1] and ranked[0] in accepted:
                top1 += 1
            if any(r in accepted for r in ranked[:3]):
                top3 += 1
            if any(r in accepted for r in ranked[:5]):
                top5 += 1
            else:
                misses.append((w, sorted(accepted), ranked[:3]))
    print(f"{label:28} n={n:3}  top-1 {top1/n:5.1%}  top-3 {top3/n:5.1%}  top-5 {top5/n:5.1%}")
    return misses


try:
    from sharada_convert.casual import WordfreqLexicon
    lex = WordfreqLexicon()
except ImportError:
    lex = None
    print("Note: wordfreq not installed; skipping Hindi lexicon evaluation")

for name, gold in (("DEV (tuned on)", DEV), ("TEST (held out)", TEST)):
    evaluate(gold, None, f"{name} no lexicon")
    if lex is not None:
        m = evaluate(gold, lex, f"{name} + Hindi lexicon")
        if "-v" in sys.argv:
            for x in m:
                print("   miss:", x)
    else:
        evaluate(gold, KashmiriLexicon(), f"{name} + Kashmiri seed")
