"""What Stata 18 gave, against statsmodels and the functions of the key.

We do not have Stata. The data and the numbers come from the tests of StatsPAI: see
`stata18/README.md`. `r/stata18.R` compares them with fixest and with sandwich.
"""

import csv
import pathlib

import numpy as np
import pandas as pd
import pytest
from statsmodels.api import OLS, WLS, Logit, add_constant

from bank import cross_check
from bank.conventions import CONVENTIONS

HERE = pathlib.Path(__file__).resolve().parent.parent
FOLDER = HERE / "stata18"
KEY = (HERE / "keys/ols_two_way_cluster/ANSWER_KEY.md").read_text(encoding="utf-8")
ONE_WAY = (HERE / "keys/ols_cluster/ANSWER_KEY.md").read_text(encoding="utf-8")
ONE_FACTOR, NO_FACTOR = (other.function for other in CONVENTIONS["ols_two_way_cluster"])
with open(FOLDER / "gave.csv", encoding="utf-8", newline="") as lines:
    GAVE = list(csv.DictReader(lines))
COMPARED = set()


def same(command, errors, rel=1e-9):
    """The standard errors by coefficient, against those of the command in Stata."""
    stata = {r["coefficient"]: float(r["std_err"]) for r in GAVE if r["command"] == command}
    assert {name: errors[name] for name in stata} == pytest.approx(stata, rel=rel)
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


def with_dummies(name, y, regressors, unit, group=None, others=(), alone=True):
    """statsmodels with one dummy for each unit, and for the years if there are any: its errors, and
    those that leave the units out of K. `alone` keeps the units that have a single row."""
    rows = pd.read_csv(FOLDER / name)
    if not alone:
        rows = rows[rows.groupby(unit)[unit].transform("size") > 1]
    dummies = pd.get_dummies(rows[[unit, *others]].astype(str), drop_first=True, dtype=float)
    X = add_constant(pd.concat([rows[regressors], dummies], axis=1))
    how = {"cov_type": "cluster", "cov_kwds": {"groups": rows[group or unit]}}
    errors, (n, k) = OLS(rows[y], X).fit(**how).bse, X.shape
    return errors, errors * np.sqrt((n - k) / (n - k + rows[unit].nunique() - 1))


def test_robust_is_hc1_and_after_xtreg_one_group_for_each_panel():
    rows, y, X = table("panel.csv", "x1", "x2")
    same("regress y x1 x2, vce(robust)", OLS(y, X).fit(cov_type="HC1").bse)
    same("xtreg y x1 x2, fe vce(robust)", with_dummies("panel.csv", "y", ["x1", "x2"], "id")[1])
    same("xtreg y x1 x2, fe vce(cluster st)", with_dummies("panel.csv", "y", ["x1", "x2"], "id", "st")[1])


def test_the_effects_with_a_single_row():
    """xtreg and areg count those rows, and reghdfe leaves them out."""
    said = (FOLDER / "README.md").read_text(encoding="utf-8")
    for name, unit in (("one_row.csv", "id"), ("absorb.csv", "firm")):
        sizes = pd.read_csv(FOLDER / name).groupby(unit).size()
        assert f"{(sizes == 1).sum()} of its {len(sizes)}" in said
    same("xtreg y x z, fe vce(cluster id)", with_dummies("one_row.csv", "y", ["x", "z"], "id")[1])
    same("areg y x1 x2, absorb(firm) vce(cluster firm)",
         with_dummies("absorb.csv", "y", ["x1", "x2"], "firm")[0])
    same("reghdfe y x1 x2, absorb(firm year) vce(cluster firm)",
         with_dummies("absorb.csv", "y", ["x1", "x2"], "firm", others=["year"], alone=False)[1])


def test_fixed_effects_inside_the_groups():
    counted, left_out = with_dummies("counties.csv", "lemp", ["d"], "countyreal", others=["year"])
    same("didregress (lemp) (d), group(countyreal) time(year)", counted)
    same("xtdidregress (lemp) (d), group(countyreal) time(year)", left_out)
    said = f"{left_out['d']:.4f} with `xtdidregress` and of {counted['d']:.4f} with `didregress`"
    assert said in ONE_WAY

    _, left_out = with_dummies("states.csv", "l_homicide", ["post", "unemployrt"], "sid", others=["year"])
    same("xtreg l_homicide post unemployrt i.year, fe vce(cluster sid)", left_out)
    same("reghdfe l_homicide post unemployrt i.year, absorb(sid) vce(cluster sid)", left_out)


def test_logit_with_groups():
    rows = pd.read_csv(FOLDER / "logit.csv")
    X = add_constant(rows[["x1", "sec0"]])
    fit = Logit(rows["bb"], X).fit(
        disp=0, method="newton", tol=1e-12, cov_type="cluster", cov_kwds={"groups": rows["cl"]})
    same("logit bb x1 sec0, vce(cluster cl)", fit.bse * np.sqrt((len(X) - 3) / (len(X) - 1)))


@pytest.mark.filterwarnings("ignore:The design matrix is rank-deficient")
def test_statsmodels_counts_a_column_that_repeats_another():
    rows, y, X = table("other.csv", "d", "x1", "x2", "x3")
    how = {"cov_type": "cluster", "cov_kwds": {"groups": rows["g"]}}
    once, twice = OLS(y, X).fit(**how), OLS(y, X.assign(again=X["x3"])).fit(**how)
    n, k = X.shape
    assert twice.bse["d"] / once.bse["d"] == pytest.approx(np.sqrt((n - k) / (n - k - 1)))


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


def two_stages():
    """With instruments the same functions serve: the regressors are what the instruments predict,
    and y changes so that the residuals are those of the regression with the regressors as they are.
    """
    rows, y, X = table("other.csv", "d", "x1", "x2", "x3")
    Z = add_constant(rows[["x1", "x2", "x3", "z1", "z2"]])
    fitted = np.asarray(Z @ np.linalg.lstsq(Z, X, rcond=None)[0])
    coef = np.linalg.solve(fitted.T @ X.to_numpy(), fitted.T @ y)
    moved = fitted @ coef + (y - X.to_numpy() @ coef)
    return rows, moved.to_numpy(), fitted, list(X)


def test_ivreg2():
    rows, moved, fitted, names = two_stages()
    for command, function in (("cluster(g yr) small", ONE_FACTOR), ("cluster(g yr)", NO_FACTOR)):
        errors = function(moved, fitted, rows["g"], rows["yr"])["std_err"]
        same(f"ivreg2 y x1 x2 x3 (d = z1 z2), {command}", dict(zip(names, errors, strict=True)))


def test_ivregress_multiplies_by_nothing_unless_it_is_told_small():
    rows, moved, fitted, names = two_stages()
    groups = {"cov_type": "cluster", "cov_kwds": {"groups": rows["g"], "use_correction": False}}
    for command, how in (("vce(robust)", {"cov_type": "HC0"}), ("vce(robust) small", {"cov_type": "HC1"}),
                         ("vce(cluster g)", groups),
                         ("vce(cluster g) small", {"cov_type": "cluster", "cov_kwds": {"groups": rows["g"]}})):
        errors = OLS(moved, fitted).fit(**how).bse
        same(f"ivregress 2sls y x1 x2 x3 (d = z1 z2), {command}", dict(zip(names, errors, strict=True)))


def three_parts(X, left, inverse, a, b, k, one_factor):
    """The variance by `a`, plus that by `b`, less that by both, with its factors for few groups."""
    both, n = a.astype(str) + " " + b.astype(str), len(left)
    fewest, total = min(a.nunique(), b.nunique()), 0
    for sign, groups in ((1, a), (1, b), (-1, both)):
        sums = pd.DataFrame(X * left[:, None]).groupby(groups.to_numpy()).sum().to_numpy()
        many = fewest if one_factor else groups.nunique()
        factor = many / (many - 1) * (n - 1) / (n - k)
        total = total + sign * factor * inverse @ sums.T @ sums @ inverse
    return total


def raised(variance):
    """The variance with its eigenvalues below 0 set to 0."""
    values, vectors = np.linalg.eigh(variance)
    assert values.min() < 0
    return vectors @ np.diag(np.maximum(values, 0)) @ vectors.T


def test_with_few_groups_the_units_can_move_the_errors():
    rows = pd.read_csv(FOLDER / "few_groups.csv")
    rows["big"] = 1000 * rows["x"] + 5
    a, b, regions, n = rows["mover"], rows["t"], rows["region"].nunique(), len(rows)
    assert b.nunique() == 6
    swept = rows - rows.groupby(rows["region"]).transform("mean").reindex(columns=rows.columns)
    errors = {}
    for x in ("x", "big"):
        # areg: with the constant, and in the units of the data
        X = np.column_stack([swept[[x, "z"]] + rows[[x, "z"]].mean(), np.ones(n)])
        y = (swept["y"] + rows["y"].mean()).to_numpy()
        inverse = np.linalg.inv(X.T @ X)
        left = y - X @ (inverse @ X.T @ y)
        V = raised(three_parts(X, left, inverse, a, b, 2 + regions, one_factor=False))
        errors[x] = dict(zip((x, "z"), np.sqrt(np.diag(V)), strict=False))
        # with one variable a thousand times larger than the other, fewer digits agree
        same(f"areg y {x} z, absorb(region) vce(cluster mover t)", errors[x], 1e-9 if x == "x" else 1e-7)
        # reghdfe: without it, and with each variable divided by its standard deviation
        X, size = swept[[x, "z"]].to_numpy(), rows[[x, "z"]].std().to_numpy()
        V = three_parts(X, left, np.linalg.inv(X.T @ X), a, b, 2 + regions, one_factor=True)
        repaired = np.sqrt(np.diag(raised(V * np.outer(size, size)))) / size
        errors[f"reghdfe {x}"] = dict(zip((x, "z"), repaired, strict=True))
    same("reghdfe y x z, absorb(region) cluster(mover t) keepsingletons", errors["reghdfe x"])
    assert errors["reghdfe big"]["z"] == pytest.approx(errors["reghdfe x"]["z"], rel=1e-9)
    assert f"gave {errors['x']['z']:.4f} as the error of one variable, and {errors['big']['z']:.5f} when" in KEY


def test_ivreg2_leaves_a_variance_below_zero():
    rows = pd.read_csv(FOLDER / "few_groups.csv")
    Z, X = add_constant(rows[["iv", "z"]]).to_numpy(), add_constant(rows[["x", "z"]]).to_numpy()
    fitted = Z @ np.linalg.lstsq(Z, X, rcond=None)[0]
    inverse = np.linalg.inv(fitted.T @ fitted)
    left = rows["y"].to_numpy() - X @ (inverse @ fitted.T @ rows["y"].to_numpy())
    variance = np.diag(three_parts(fitted, left, inverse, rows["mover"], rows["t"], 3, one_factor=True))
    same("ivreg2 y z (x = iv), cluster(mover t) small", {"x": np.sqrt(variance[1])})
    assert variance[2] == pytest.approx(-0.0015138853824679451, rel=1e-9)  # what Stata 18 kept


def test_every_command_was_compared_and_is_told():
    said = (FOLDER / "README.md").read_text(encoding="utf-8")
    assert COMPARED == {row["command"] for row in GAVE}
    for row in GAVE:
        assert row["source"] in said
        assert row["command"].replace(" [aw=w]", "") in said
