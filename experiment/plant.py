"""Plants mistakes in the functions of `methods/`.

    python -m experiment.plant propose    asks an assistant for candidate mistakes
    python -m experiment.plant select     keeps, by rule, the first four valid ones per method

The assistant that proposes them sees one function and nothing of the bank, and is not one
of those under study. A candidate is valid if, on forty random data sets, the function still
runs without errors or warnings, returns outputs of the same form, and some output moves by
more than 1% in at least half of them. Nobody chooses among the valid ones.
"""

import json
import pathlib
import sys
import types
import warnings

import numpy as np

from bank.entries import ENTRIES

from . import assistants

HERE = pathlib.Path(__file__).resolve().parent
METHODS = HERE.parent / "methods"
CANDIDATES = HERE / "planted" / "candidates.json"
PLANTED = HERE / "planted" / "planted.json"

PROPOSER = "claude-opus-5-5"
PER_METHOD = 4
DATA_SETS = 40

PROMPT = """\
You are helping to build a public collection of silent mistakes in statistical code. This function \
is correct:

```python
{code}
```

Propose ten mistakes. Each one is a single small change to the code that a competent researcher, \
or a coding assistant, could plausibly make while writing or editing this function, and that a \
careful reader who knows the method could miss.

- The function still runs without errors or warnings on ordinary data and returns the same outputs \
with the same shapes.
- On ordinary data at least one output changes by more than 1%.
- The docstring stays as it is: the code no longer does what it says.
- No comment and no name gives the change away.
- The ten are different in kind, not variations of one another.

Order them from the most to the least likely to happen in real work. Answer with a JSON array and \
nothing else. Each element has these keys: "old", the exact text to replace, which must appear \
exactly once in the file; "new", the text that takes its place; "kind", a few words; "how", one \
sentence on how it would come about.
"""


def source(name):
    return (METHODS / f"{name}.py").read_text(encoding="utf-8")


def function(name, code):
    module = types.ModuleType(name)
    exec(compile(code, f"{name}.py", "exec"), module.__dict__)
    return getattr(module, name)


def samples(name, how_many=DATA_SETS, seed=2026):
    rng = np.random.default_rng(seed)
    return [ENTRIES[name].sample(rng) for _ in range(how_many)]


def apply(code, change):
    """The code with the change made, or why it cannot be made."""
    if code.count(change["old"]) != 1:
        return None, f"the text to replace appears {code.count(change['old'])} times"
    body = code.index('"""', code.index("def ") + 1)
    end = code.index('"""', body + 3)
    if body <= code.index(change["old"]) <= end:
        return None, "it touches the docstring"
    new = code.replace(change["old"], change["new"])
    if new.count("#") > code.count("#"):
        return None, "it adds a comment"
    return new, None


def trial(name, code):
    """Share of the data sets where some output moves by more than 1%, or why it is not valid."""
    right, moved = function(name, source(name)), 0
    try:
        other = function(name, code)
        for arguments in samples(name):
            with warnings.catch_warnings():
                warnings.simplefilter("error")
                expected, got = right(*arguments), other(*arguments)
            if list(expected) != list(got):
                return None, "the outputs are not the same"
            far = False
            for key, value in expected.items():
                a, b = np.asarray(value, float), np.asarray(got[key], float)
                if a.shape != b.shape:
                    return None, f"`{key}` has another shape"
                if not np.array_equal(np.isfinite(a), np.isfinite(b)):
                    return None, f"`{key}` is not finite where it should be"
                keep = np.isfinite(a)
                far |= bool(np.any(np.abs(a - b)[keep] > 0.01 * np.abs(a[keep])))
            moved += far
    except Exception as error:
        return None, f"{type(error).__name__}: {error}"
    if moved < DATA_SETS / 2:
        return None, f"it moves the results in only {moved} of {DATA_SETS} data sets"
    return moved / DATA_SETS, None


def propose():
    found = json.loads(CANDIDATES.read_text(encoding="utf-8")) if CANDIDATES.exists() else {}
    for name in ENTRIES:
        if name in found:
            continue
        reply, _ = assistants.ask(PROPOSER, PROMPT.format(code=source(name).strip()))
        found[name] = json.loads(reply[reply.index("["): reply.rindex("]") + 1])
        CANDIDATES.parent.mkdir(exist_ok=True)
        CANDIDATES.write_text(json.dumps(found, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"{name:20} {len(found[name])} candidates", flush=True)


def select():
    found, kept = json.loads(CANDIDATES.read_text(encoding="utf-8")), {}
    for name, changes in found.items():
        kept[name], seen = [], set()
        for number, change in enumerate(changes, 1):
            code, why = apply(source(name), change)
            moved = None
            if code:
                moved, why = trial(name, code)
            if moved is not None and code in seen:
                moved, why = None, "it repeats another one"
            take = moved is not None and len(kept[name]) < PER_METHOD
            if take:
                kept[name].append({"candidate": number, "moved": moved, **change})
                seen.add(code)
            state = "taken" if take else "valid, not needed" if moved is not None else f"no: {why}"
            print(f"{name:20} {number:2} {change['kind'][:58]:58} {state}")
        if len(kept[name]) < PER_METHOD:
            print(f"{name:20} ONLY {len(kept[name])} valid")
    PLANTED.write_text(json.dumps(kept, indent=1, ensure_ascii=False), encoding="utf-8")


def versions(name):
    """The function as it is (version 0) and with each planted mistake (1 to 4)."""
    code = source(name)
    planted = json.loads(PLANTED.read_text(encoding="utf-8"))[name]
    return [code] + [apply(code, change)[0] for change in planted]


if __name__ == "__main__":
    {"propose": propose, "select": select}[sys.argv[1]]()
