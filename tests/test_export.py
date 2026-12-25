"""keys/examples.json, which other languages read, says what the bank says."""

import json
import math

from bank.export import OPEN, open_examples


def same(one, other):
    if isinstance(one, dict):
        return one.keys() == other.keys() and all(same(one[k], other[k]) for k in one)
    if isinstance(one, list):
        return len(one) == len(other) and all(map(same, one, other))
    if isinstance(one, float) or isinstance(other, float):
        return math.isclose(one, other, rel_tol=1e-5)      # each computer rounds its own way
    return one == other


def test_file_is_up_to_date():
    kept = json.loads(OPEN.read_text(encoding="utf-8"))
    assert same(kept, json.loads(json.dumps(open_examples())))


def test_nothing_that_belongs_to_others_is_given_away():
    kept = json.loads(OPEN.read_text(encoding="utf-8"))
    assert not {"stratified_mean", "cluster_mean", "poststratified_mean", "ols_cluster",
                "ols_two_way_cluster", "newey_west"} & set(kept)
