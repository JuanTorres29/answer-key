"""Writes the published examples in a file that R can read: .cache/examples.json

    python -m bank.export

It is not kept in the repository, because some of the tables belong to their authors.
"""

import inspect
import json
import pathlib

import numpy as np

from .__main__ import METHODS, load
from .entries import ENTRIES

FILE = pathlib.Path(__file__).resolve().parent.parent / ".cache" / "examples.json"


def plain(value):
    if isinstance(value, dict):
        return {k: plain(v) for k, v in value.items()}
    if isinstance(value, float) and np.isnan(value):
        return None
    if isinstance(value, (list, tuple, np.ndarray)):
        return [plain(v) for v in (value.tolist() if isinstance(value, np.ndarray) else value)]
    return value.item() if isinstance(value, np.generic) else value


def main():
    out = {}
    for name, entry in ENTRIES.items():
        arguments = list(inspect.signature(load(name, METHODS / f"{name}.py")).parameters)
        out[name] = [
            {
                "name": example.name,
                "arguments": dict(zip(arguments, map(plain, example.arguments()))),
                "published": {k: [v] if isinstance(v, str) else list(v)
                              for k, v in example.published.items()},
            }
            for example in entry.examples
        ]
    FILE.parent.mkdir(exist_ok=True)
    FILE.write_text(json.dumps(out), encoding="utf-8")
    print(f"{FILE.name}: {sum(map(len, out.values()))} examples of {len(out)} methods")


if __name__ == "__main__":
    main()
