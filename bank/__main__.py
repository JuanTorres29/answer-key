"""Checks a function, or all of `methods/`, against the bank.

    python -m bank                      every method in methods/
    python -m bank kaplan_meier f.py    the function `kaplan_meier` defined in f.py
"""

import importlib.util
import pathlib
import sys

import numpy as np

from .check import against_examples, against_laws, convention_of
from .entries import ENTRIES

METHODS = pathlib.Path(__file__).resolve().parent.parent / "methods"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return getattr(module, name)


def main(arguments):
    if arguments:
        jobs = [(arguments[0], pathlib.Path(arguments[1]))]
    else:
        jobs = [(name, METHODS / f"{name}.py") for name in ENTRIES]

    wrong = 0
    for name, path in jobs:
        function, entry = load(name, path), ENTRIES[name]
        problems = against_examples(function, entry) + against_laws(function, entry)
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
