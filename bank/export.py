"""Writes the published examples in files that other languages can read.

    python -m bank.export

    keys/examples.json      the examples whose data are typed in this repository, with what each
                            other convention gives on them; `r/agrees.R` reads it
    .cache/examples.json    all of them, with what the function of the key gives and then what
                            each convention does, for `r/packages.R` and `r/options.R`. It is not
                            kept in the repository, because some of the tables belong to their
                            authors
"""

import inspect
import json
import pathlib
import re

import numpy as np

from .check import call, load
from .conventions import CONVENTIONS, FOLLOWS
from .entries import ENTRIES
from .options import OWN

ROOT = pathlib.Path(__file__).resolve().parent.parent
ALL, OPEN = ROOT / ".cache" / "examples.json", ROOT / "keys" / "examples.json"
AS_IT_IS = re.compile(r"^`?(\w+)`?$")     # an output of the function, and not made from several


def plain(value):
    if isinstance(value, dict):
        return {k: plain(v) for k, v in value.items()}
    if isinstance(value, float) and np.isnan(value):
        return None
    if isinstance(value, (list, tuple, np.ndarray)):
        return [plain(v) for v in (value.tolist() if isinstance(value, np.ndarray) else value)]
    return value.item() if isinstance(value, np.generic) else value


def every_example():
    out = {}
    for name, entry in ENTRIES.items():
        arguments = list(inspect.signature(load(name)).parameters)
        out[name] = [
            {
                "name": example.name,
                "arguments": dict(zip(arguments, map(plain, example.arguments()))),
                "published": {k: [v] if isinstance(v, str) else list(v)
                              for k, v in example.published.items()},
                "gives": {
                    convention: plain(call(function, example.arguments()))
                    for convention, function in [
                        (OWN.get(name, "The key"), load(name)),
                        *((other.name, other.function) for other in CONVENTIONS[name]),
                    ]
                },
            }
            for example in entry.examples
        ]
    return out


def open_examples():
    """The examples that can be given away, with the outputs that a function returns as they are."""
    out = {}
    for name, examples in every_example().items():
        kept = []
        for example, given in zip(ENTRIES[name].examples, examples):
            published = {
                AS_IT_IS.match(output)[1]: values
                for output, values in given["published"].items() if AS_IT_IS.match(output)
            }
            if example.table or not published:
                continue
            others = []
            for other in CONVENTIONS[name]:
                got = call(other.function, example.arguments())
                gives = {
                    output: [float(f"{v:.7g}") for v in np.ravel(np.asarray(got[output], float))]
                    for output in published if output in got
                }
                if gives:
                    others.append({"name": other.name, "who": other.who, "gives": gives})
            kept.append({
                "name": given["name"], "arguments": given["arguments"], "published": published,
                "source": example.source, "others": others,
            })
        if kept:
            out[name] = {"title": ENTRIES[name].title, "follows": FOLLOWS[name], "examples": kept}
    return out


def main():
    everything, kept = every_example(), open_examples()
    ALL.parent.mkdir(exist_ok=True)
    ALL.write_text(json.dumps(everything), encoding="utf-8")
    text = json.dumps(kept, indent=1, ensure_ascii=False)
    OPEN.write_text(text + "\n", encoding="utf-8", newline="\n")
    print(f"all: {sum(map(len, everything.values()))} examples of {len(everything)} methods; "
          f"to give away: {sum(len(m['examples']) for m in kept.values())} of {len(kept)}")


if __name__ == "__main__":
    main()
