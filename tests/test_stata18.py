"""What Stata 18 gave, against statsmodels and the functions of the key.

We do not have Stata. The data and the numbers come from the tests of StatsPAI: see
`stata18/README.md`. `r/stata18.R` compares them with fixest and with sandwich.
"""

import csv
import pathlib

import numpy as np
import pandas as pd
import pytest
from statsmodels.api import OLS, WLS, add_constant

from bank import cross_check
from bank.conventions import CONVENTIONS

HERE = pathlib.Path(__file__).resolve().parent.parent
FOLDER = HERE / "stata18"
KEY = (HERE / "keys/ols_two_way_cluster/ANSWER_KEY.md").read_text(encoding="utf-8")
ONE_FACTOR, NO_FACTOR = (other.function for other in CONVENTIONS["ols_two_way_cluster"])
with open(FOLDER / "gave.csv", encoding="utf-8", newline="") as lines:
    GAVE = list(csv.DictReader(lines))
COMPARED = set()


def same(command, errors):
    """The standard errors by coefficient, against those of the command in Stata."""
    stata = {r["coefficient"]: float(r["std_err"]) for r in GAVE if r["command"] == command}
    assert {name: errors[name] for name in stata} == pytest.approx(stata, rel=1e-9)
    COMPARED.add(command)


def table(name, *regressors):
    rows = pd.read_csv(FOLDER / name)
    if "t" in rows:
        rows = rows.sort_values("t")
    X = add_constant(rows[list(regressors)].astype(float)).rename(columns={"const": "_cons"})
    return rows, rows["y"].astype(float), X


def test_regress_with_one_grouping_and_newey():
    rows, y, X = table("other.csv", "d", "x1", "x2", "x3")
    same("regress y d x1 x2 x3, vce(cluster g)",
         cross_check.ols_cluster(y, X, rows["g"])["std_err"])
    same("newey y d x1 x2 x3, lag(4)", cross_check.newey_west(y, X, 4)["std_err"])


def test_regress_with_two_groupings():
    rows, y, X = table("regress_two.csv", "x1", "x2")
    how = {"cov_type": "cluster", "cov_kwds": {"groups": rows[["a", "b"]].to_numpy()}}
    same("regress y x1 x2 [aw=w], vce(cluster a b)", WLS(y, X, weights=rows["w"]).fit(**how).bse)

    # without weights, an eigenvalue comes out below zero: Stata sets it to zero, statsmodels not
    fit = OLS(y, X).fit(**how)
    values, vectors = np.linalg.eigh(fit.cov_params())
    assert (values < 0).sum() == 1
    raised = vectors @ np.diag(np.maximum(values, 0)) @ vectors.T
    same("regress y x1 x2, vce(cluster a b)", dict(zip(X, np.sqrt(np.diag(raised)), strict=True)))
    smaller = 100 * (1 - fit.bse.to_numpy() / np.sqrt(np.diag(raised))).max()
    assert f"one of the errors of statsmodels is {smaller:.0f}% smaller" in KEY


def test_reghdfe():
    rows, y, X = table("reghdfe_two.csv", "x")
    errors = ONE_FACTOR(y.to_numpy(), X.to_numpy(), rows["g1"], rows["g2"])["std_err"]
    same("reghdfe y x, noabsorb vce(cluster g1 g2)", dict(zip(X, errors, strict=True)))


def test_ivreg2():
    """With instruments the same functions serve: the regressors are what the instruments predict,
    and y changes so that the residuals are those of the regression with the regressors as they are.
    """
    rows, y, X = table("other.csv", "d", "x1", "x2", "x3")
    Z = add_constant(rows[["x1", "x2", "x3", "z1", "z2"]])
    fitted = np.asarray(Z @ np.linalg.lstsq(Z, X, rcond=None)[0])
    coef = np.linalg.solve(fitted.T @ X.to_numpy(), fitted.T @ y)
    moved = fitted @ coef + (y - X.to_numpy() @ coef)
    for command, function in (("cluster(g yr) small", ONE_FACTOR), ("cluster(g yr)", NO_FACTOR)):
        errors = function(moved.to_numpy(), fitted, rows["g"], rows["yr"])["std_err"]
        same(f"ivreg2 y x1 x2 x3 (d = z1 z2), {command}", dict(zip(X, errors, strict=True)))


def test_every_command_was_compared_and_is_told():
    said = (FOLDER / "README.md").read_text(encoding="utf-8")
    assert COMPARED == {row["command"] for row in GAVE}
    for row in GAVE:
        assert row["source"] in said
        assert row["command"].replace(" [aw=w]", "") in said
