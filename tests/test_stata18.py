"""Errors clustered by two variables: what Stata 18 gave, against statsmodels.

We do not have Stata. The authors of StatsPAI (MIT license) made the 600 rows of `r/stata18.csv` and
ran `regress y x1 x2, vce(cluster a b)` in Stata 18, with and without `[aw=w]`. The numbers are those
in its tests:
https://github.com/brycewang-stanford/StatsPAI/blob/0f1a33a5b4b56e3062f26eed6c11e23b5e95da18/tests/test_b6_regress_twoway_cluster_df.py

`r/stata18.R` compares them with fixest and with sandwich.
"""

import pathlib

import numpy as np
import pandas as pd
import pytest
from statsmodels.api import OLS, WLS, add_constant

HERE = pathlib.Path(__file__).resolve().parent.parent
ROWS = pd.read_csv(HERE / "r/stata18.csv")
KEY = (HERE / "keys/ols_two_way_cluster/ANSWER_KEY.md").read_text(encoding="utf-8")
STATA = [7.3150587512089, 0.050112202130134, 2.7135526626085]
STATA_WEIGHTED = [7.4047107866246, 0.078623974918422, 3.0619244055743]


def fitted(model, **more):
    y, X = ROWS["y"].astype(float), add_constant(ROWS[["x1", "x2"]].astype(float))
    groups = ROWS[["a", "b"]].to_numpy()
    return model(y, X, **more).fit(cov_type="cluster", cov_kwds={"groups": groups})


def test_with_weights_it_is_the_formula_of_the_key():
    errors = fitted(WLS, weights=ROWS["w"]).bse
    assert errors.to_numpy() == pytest.approx(STATA_WEIGHTED, rel=1e-9)


def test_an_eigenvalue_below_zero_is_set_to_zero():
    fit = fitted(OLS)
    values, vectors = np.linalg.eigh(fit.cov_params().to_numpy())
    assert (values < 0).sum() == 1
    raised = vectors @ np.diag(np.maximum(values, 0)) @ vectors.T
    assert np.sqrt(np.diag(raised)) == pytest.approx(STATA, rel=1e-9)
    smaller = 100 * (1 - fit.bse.to_numpy() / STATA)
    assert f"one of the errors of statsmodels is {smaller.max():.0f}% smaller" in KEY


def test_the_key_says_where_the_numbers_are():
    assert __doc__.split("in its tests:\n")[1].split("\n")[0] in KEY
