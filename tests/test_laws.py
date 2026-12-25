"""The laws let pass what a search leaves undone, and not what a function does wrong."""

import pytest
from statsmodels.stats.meta_analysis import combine_effects

from bank.check import against_examples, against_laws, load
from bank.entries import ENTRIES


def pooled(effect, variance):
    """statsmodels 0.15.0 leaves a variance between studies that comes out negative."""
    fit = combine_effects(effect, variance, method_re="dl")
    return {
        "mean": fit.mean_effect_re, "std_err": fit.sd_eff_w_re, "tau2": fit.tau2, "q": fit.q,
        "i2": 100 * fit.i2,
    }


def test_a_law_finds_what_the_printed_example_does_not():
    entry = ENTRIES["random_effects"]
    assert against_examples(pooled, entry) == []
    assert against_laws(pooled, entry) == [entry.laws[0].text]


@pytest.mark.parametrize("off, breaks", [(5e-4, 0), (5e-3, 1)])
def test_how_far_from_the_top_a_search_may_stop(off, breaks):
    """In standard errors of the coefficient."""
    right = load("cox_regression")

    def cox(time, event, X):
        got = right(time, event, X)
        return {**got, "coef": got["coef"] + off * got["std_err"]}

    assert len(against_laws(cox, ENTRIES["cox_regression"])) == breaks
