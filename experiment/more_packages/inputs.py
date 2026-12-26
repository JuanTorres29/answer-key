"""The data that every package gets: the published examples, and twenty sets made up per method.

    python -m experiment.more_packages.inputs inputs.json
"""

import inspect
import json
import pathlib
import sys

import numpy as np

from bank.check import load
from bank.entries import ENTRIES
from bank.export import plain

METHODS = (
    "kaplan_meier", "logrank_test", "cox_regression", "icc_agreement", "random_effects",
    "mantel_haenszel", "stratified_mean", "cluster_mean", "ols_cluster", "ols_two_way_cluster",
    "mack_chain_ladder", "buhlmann_straub", "benjamini_hochberg",
)
MADE_UP = 20


def inputs():
    """For each method, a list of data sets; each one has the arguments of our function, by name."""
    out = {}
    for place, method in enumerate(METHODS):
        entry, rng = ENTRIES[method], np.random.default_rng(1000 + place)
        names = list(inspect.signature(load(method)).parameters)
        sets = [example.arguments() for example in entry.examples]
        sets += [entry.sample(rng) for _ in range(MADE_UP)]
        out[method] = [dict(zip(names, map(plain, given))) for given in sets]
    return out


if __name__ == "__main__":
    pathlib.Path(sys.argv[1]).write_text(json.dumps(inputs()), encoding="utf-8")
