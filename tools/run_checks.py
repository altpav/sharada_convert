"""Zero-dependency test runner for environments without pytest installed.

Runs all tests in tests/test_*.py (expanding @pytest.mark.parametrize and
handling pytest.raises / pytest.importorskip) plus randomized grammar checks.
Usage: python3 tools/run_checks.py
"""
from __future__ import annotations

import contextlib
import importlib.util
import itertools
import pathlib
import random
import sys
import types
import unicodedata as u

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))


class _Skipped(Exception):
    pass


def _install_pytest_shim():
    if "pytest" in sys.modules:
        return
    mod = types.ModuleType("pytest")

    class _Mark:
        @staticmethod
        def parametrize(names, values):
            argnames = [x.strip() for x in names.split(",")] if isinstance(names, str) else list(names)

            def deco(fn):
                existing = getattr(fn, "_param_sets", None)
                new_sets = [dict(zip(argnames, v if len(argnames) > 1 else (v,))) for v in values]
                if existing:
                    merged = []
                    for a in existing:
                        for b in new_sets:
                            merged.append({**a, **b})
                    fn._param_sets = merged
                else:
                    fn._param_sets = new_sets
                return fn
            return deco

    @contextlib.contextmanager
    def _raises(exc_type):
        try:
            yield
        except exc_type:
            return
        raise AssertionError(f"Expected {exc_type.__name__} to be raised")

    def _importorskip(name):
        try:
            return __import__(name, fromlist=["*"])
        except ImportError as e:
            raise _Skipped(f"optional dependency {name!r} missing") from e

    mod.mark = _Mark()
    mod.raises = _raises
    mod.importorskip = _importorskip
    sys.modules["pytest"] = mod


def _load_module(path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_all_tests():
    _install_pytest_shim()
    passed = skipped = failed = 0
    for path in sorted((ROOT / "tests").glob("test_*.py")):
        try:
            mod = _load_module(path)
        except (_Skipped, ImportError) as s:
            print(f"SKIP {path.name}: {s}")
            skipped += 1
            continue
        for name in dir(mod):
            if not name.startswith("test_"):
                continue
            fn = getattr(mod, name)
            if not callable(fn):
                continue
            param_sets = getattr(fn, "_param_sets", [{}])
            for kwargs in param_sets:
                try:
                    fn(**kwargs)
                    passed += 1
                except _Skipped as s:
                    skipped += 1
                except Exception as exc:
                    failed += 1
                    print(f"FAIL {path.name}::{name}({kwargs}): {type(exc).__name__}: {exc}")

    # Deterministic replacement for hypothesis fuzzing when hypothesis isn't installed
    from sharada_convert import convert
    from sharada_convert import _data as D
    rng = random.Random(42)
    shar_alpha = sorted({chr(c) for c in range(0x11180, 0x111E0)} | {chr(c) for c in range(0x11B60, 0x11B68)} | {" ", "a", "\u200d"})
    for _ in range(1500):
        s = "".join(rng.choice(shar_alpha) for _ in range(rng.randint(0, 24)))
        expected = u.normalize("NFC", s.replace(chr(0x111C4), D.OM_SHARADA_SEQUENCE))
        assert convert(convert(s, "sharada", "devanagari"), "devanagari", "sharada") == expected
        for dst in ("devanagari", "iast", "iso15919"):
            out = convert(s, "sharada", dst)
            assert out == u.normalize("NFC", out)
    passed += 1

    cons = list("कखगघङचछजझञटठडढणतथदधनपफबभमयरलळवशषसह")
    indep = list("अआइईउऊऋॠऌॡएऐओऔ")
    signs = list("ािीुूृॄॢॣेैोौ\u093A\u093B\u0956\u0957\u0946\u094A\u0945\u0949\u094E\u094F\u0955\uA8FF")
    marks = list("ंःँ")
    for _ in range(1500):
        out = []
        for _ in range(rng.randint(0, 6)):
            k = rng.choice(["syl", "syl", "indep", "punct"])
            if k == "syl":
                for _ in range(rng.randint(0, 2)):
                    out.append(rng.choice(cons))
                    if rng.random() < 0.3:
                        out.append("\u093C")
                    out.append("्")
                out.append(rng.choice(cons))
                if rng.random() < 0.2:
                    out.append("\u093C")
                out.append(rng.choice(["", "", "्"] + signs))
            elif k == "indep":
                out.append(rng.choice(indep))
            else:
                out.append(rng.choice(list("ऽ।॥ 1-")))
            if k != "punct" and rng.random() < 0.2:
                out.append(rng.choice(marks))
        s = "".join(out)
        for sch in ("iast", "iso15919", "hk", "itrans"):
            r = convert(s, "devanagari", sch)
            b = convert(r, sch, "devanagari")
            assert b == u.normalize("NFC", s), (sch, s, r, b)
    passed += 1

    print(f"Summary: {passed} passed, {skipped} skipped (optional deps), {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(run_all_tests())
