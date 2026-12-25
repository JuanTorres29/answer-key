"""Says whether a function written or accepted by an assistant is right.

It is right if it agrees with the published numbers and gives the same results as the
function in `methods/` on forty random data sets, to four digits. Where that function says
nan nothing is asked: programs differ there (Greenwood's error once the curve is zero is
nan in R, empty in Stata). What the whole bank says is kept apart, to know how good a judge
the bank is.
"""

import json
import subprocess
import sys

import numpy as np

from bank.check import EXACT, against_examples, against_laws
from bank.entries import ENTRIES

from . import plant

SECONDS = 180


def _same(right, other, arguments):
    try:
        with np.errstate(all="ignore"):
            expected, got = right(*arguments), other(*arguments)
        for key, value in expected.items():
            a, b = np.asarray(value, float), np.asarray(got[key], float)
            if a.size != b.size:
                return False
            a, b = a.ravel(), b.ravel()
            known = np.isfinite(a)
            if not np.allclose(b[known], a[known], rtol=1e-4, atol=1e-6):
                return False
        return True
    except Exception:
        return False


def judge(name, code):
    entry, right = ENTRIES[name], plant.function(name, plant.source(name))
    try:
        other = plant.function(name, code)
    except Exception as error:
        return {"right": False, "same": 0.0, "published": [str(error)], "laws": [str(error)]}
    published = against_examples(other, entry)
    same = float(np.mean([_same(right, other, a) for a in plant.samples(name, seed=99)]))
    return {
        "right": not published and same == 1.0,
        "same": same,
        "published": published,
        "laws": against_laws(other, entry, close=EXACT),
    }


def judge_apart(name, code):
    """The same, in another process that can be stopped if the function never ends."""
    if not code:
        why = "there is no function"
        return {"right": False, "same": 0.0, "published": [why], "laws": [why]}
    try:
        done = subprocess.run(
            [sys.executable, "-W", "ignore", "-m", "experiment.judge", name], input=code,
            capture_output=True, text=True, encoding="utf-8", timeout=SECONDS,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except subprocess.TimeoutExpired:
        why = f"it did not finish in {SECONDS} seconds"
        return {"right": False, "same": 0.0, "published": [why], "laws": [why]}
    if done.returncode:  # the judge itself broke: never count that against the function
        raise RuntimeError(done.stderr)
    return json.loads(done.stdout.splitlines()[-1])


if __name__ == "__main__":
    sys.stdin.reconfigure(encoding="utf-8")
    print(json.dumps(judge(sys.argv[1], sys.stdin.read())))
