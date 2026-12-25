"""Compares a function with what the bank knows about its method."""

import importlib.util
import pathlib
import warnings
import zlib

import numpy as np

from .conventions import CONVENTIONS

METHODS = pathlib.Path(__file__).resolve().parent.parent / "methods"
REPEATS = 50          # random data sets on which each law is tried
CLOSE = 1e-3          # a law that fails by less is where a search stopped, not a mistake
EXACT = 1e-7          # and our own functions follow them up to floating point
LOOSE = 1e-4          # the other conventions are here in their plainest form, and some search,
FEWER = 10            # which takes longer


def load(name, path=None):
    """The function `name` of a file, or that of methods/."""
    spec = importlib.util.spec_from_file_location(name, path or METHODS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return getattr(module, name)


def completed(function, reference, only):
    """A function that gives some outputs of a method, with the others from a reference."""

    def both(*arguments):
        theirs = function(*arguments)
        return {**reference(*arguments), **{name: theirs[name] for name in only}}

    return both


def printed(text):
    """The number in a printed text, and how far from it another number still agrees.

    Half a unit of the last digit, plus the little that is lost when a program rounds twice, as
    R does when it prints a table: 23.92049, to four decimals and then to three, is 23.921.
    """
    decimals = len(text.split(".")[1]) if "." in text else 0
    return float(text), 0.55 * 10.0**-decimals


def call(function, arguments):
    # what the function is asked for is the method: every list arrives as an array
    arguments = [np.array(a) if isinstance(a, list) else a for a in arguments]
    with warnings.catch_warnings(), np.errstate(all="ignore"):
        warnings.simplefilter("ignore")
        return function(*arguments)


def against_examples(function, entry):
    """The published numbers that the function does not reproduce, in words."""
    problems = []
    for example in entry.examples:
        try:
            got = call(function, example.arguments())
            got = example.pick(got) if example.pick else got
            for name, text in example.published.items():
                if name not in got:
                    problems.append(f"{example.name}: the function does not give {name}")
                    continue
                values = np.ravel(np.asarray(got[name], dtype=float))
                texts = [text] if isinstance(text, str) else text
                if len(values) != len(texts):
                    problems.append(f"{example.name}: {name} has {len(values)} values")
                    continue
                for value, one in zip(values, texts):
                    number, slack = printed(one)
                    if not abs(value - number) <= slack:
                        problems.append(f"{example.name}: {name} is {value:.7g}, published {one}")
        except Exception as error:
            problems.append(f"{example.name}: {type(error).__name__}: {error}")
    return problems


def against_laws(function, entry, repeats=REPEATS, close=CLOSE):
    """The laws that the function breaks, in words."""
    problems = []
    for law in entry.laws:
        rng = np.random.default_rng(zlib.crc32(law.text.encode()))
        for _ in range(repeats):
            try:
                with warnings.catch_warnings(), np.errstate(all="ignore"):
                    warnings.simplefilter("ignore")
                    pairs = law.check(function, rng)
                holds = all(
                    np.allclose(got, right, rtol=close, atol=0, equal_nan=True)
                    for got, right in pairs
                )
            except Exception as error:
                problems.append(f"{law.text} ({type(error).__name__}: {error})")
                break
            if not holds:
                problems.append(law.text)
                break
    return problems


def named(method, words):
    """The accepted convention of a method that has these words in its name."""
    known = CONVENTIONS[method]
    found = [other for other in known if words.lower() in other.name.lower()]
    if len(found) != 1:
        names = "".join(f"\n- {other.name}" for other in known)
        many = "more than one" if found else "none"
        raise ValueError(f"{words!r} is in the name of {many} of these conventions:{names}")
    return found[0]


def against_convention(function, method, entry, other, only=None):
    """What a function does not do as another accepted convention does, in words."""
    ours = load(method)

    def reference(*arguments):
        return {**ours(*arguments), **other.function(*arguments)}

    if only:
        function = completed(function, reference, only)
    problems = []
    for example in entry.examples:
        try:
            got = call(function, example.arguments())
            expected = call(reference, example.arguments())
            for name, values in expected.items():
                if name not in got:
                    problems.append(f"{example.name}: the function does not give {name}")
                    continue
                values, mine = np.ravel(values), np.ravel(np.asarray(got[name], float))
                if len(mine) != len(values):
                    problems.append(f"{example.name}: {name} has {len(mine)} values")
                    continue
                for one, value in zip(mine, values):
                    if not np.isclose(one, value, rtol=1e-4, atol=1e-9, equal_nan=True):
                        problems.append(
                            f"{example.name}: {name} is {one:.7g}, and that way gives {value:.7g}"
                        )
        except Exception as error:
            problems.append(f"{example.name}: {type(error).__name__}: {error}")
    # a law may hold only for the convention of the key: what the other one breaks does not count
    broken = against_laws(function, entry, FEWER, LOOSE)
    if broken:
        not_its = against_laws(reference, entry, FEWER, LOOSE)
        broken = [law for law in broken if law not in not_its]
    return problems + broken


def convention_of(function, name, entry, only=None):
    """The other accepted convention that gives what the function gives, or None."""
    for other in CONVENTIONS.get(name, []):
        try:
            for example in entry.examples:
                got = call(function, example.arguments())
                expected = call(other.function, example.arguments())
                for output, values in expected.items():
                    if only and output not in only:
                        continue
                    values, mine = np.ravel(values), np.ravel(np.asarray(got[output], float))
                    np.testing.assert_allclose(mine, values, rtol=1e-4, atol=1e-9)
            return other
        except Exception:
            continue
    return None
