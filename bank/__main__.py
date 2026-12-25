"""Checks a function, or all of `methods/`, against the bank.

    python -m bank                      every method in methods/
    python -m bank kaplan_meier f.py    the function `kaplan_meier` defined in f.py
"""

import sys

import numpy as np

from .check import CLOSE, EXACT, against_examples, against_laws, convention_of, load
from .entries import ENTRIES


def main(arguments):
    jobs = [tuple(arguments[:2])] if arguments else [(name, None) for name in ENTRIES]

    wrong = 0
    for name, path in jobs:
        function, entry = load(name, path), ENTRIES[name]
        close = CLOSE if path else EXACT
        problems = against_examples(function, entry)
        problems += against_laws(function, entry, close=close)
        wrong += bool(problems)
        numbers = sum(np.size(v) for e in entry.examples for v in e.published.values())
        state = "WRONG" if problems else "agrees"
        print(f"{state:7} {name:20} {numbers:3} published numbers, {len(entry.laws)} laws")
        for problem in problems:
            print("        -", problem)
        other = convention_of(function, name, entry) if problems else None
        if other:
            print(f"        It follows another convention. {other.name}. {other.who}")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
