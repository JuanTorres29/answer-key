"""The interval of a survival curve: the numbers that Stata and R print for the same patients.

Placebo group of Freireich et al. (1963). Both outputs are in G. Rodriguez, "Kaplan-Meier",
https://grodri.github.io/demography/kaplanmeier
"""

import numpy as np
import pytest

from bank import data
from bank.check import load
from bank.render import conventions

STATA = """0.9048 0.6700 0.9753
0.8095 0.5689 0.9239
0.7619 0.5194 0.8933
0.6667 0.4254 0.8250
0.5714 0.3380 0.7492
0.3810 0.1831 0.5778
0.2857 0.1166 0.4818
0.1905 0.0595 0.3774
0.1429 0.0357 0.3212
0.0952 0.0163 0.2612
0.0476 0.0033 0.1970"""

R = """0.9048 0.78754 1.000
0.8095 0.65785 0.996
0.7619 0.59988 0.968
0.6667 0.49268 0.902
0.5714 0.39455 0.828
0.3810 0.22085 0.657
0.2857 0.14529 0.562
0.1905 0.07887 0.460
0.1429 0.05011 0.407
0.0952 0.02549 0.356
0.0476 0.00703 0.322"""

Z = 1.959964


def on_the_log(share, error):
    return share * np.exp(-Z * error / share), np.minimum(1, share * np.exp(Z * error / share))


def on_the_log_of_minus_the_log(share, error):
    width = Z * error / (share * -np.log(share))
    return share ** np.exp(width), share ** np.exp(-width)


@pytest.mark.parametrize("printed, scale", [(STATA, on_the_log_of_minus_the_log), (R, on_the_log)])
def test_both_programs_are_right(printed, scale):
    curve = load("kaplan_meier")(data.PLACEBO, [1] * len(data.PLACEBO))
    share, error = np.array(curve["survival"], float), np.array(curve["std_err"], float)
    alive = share > 1e-9
    share, error = share[alive], error[alive]
    rows = [line.split() for line in printed.splitlines()]
    assert len(rows) == len(share)
    for row, got in zip(rows, zip(share, *scale(share, error))):
        for text, value in zip(row, got):
            assert f"{value:.{len(text.split('.')[1])}f}" == text


def test_the_key_says_so():
    text = conventions("kaplan_meier")
    assert "0.0255 to 0.356 in R and 0.0163 to 0.2612 in Stata" in text
    share, r_low, r_high = R.splitlines()[9].split()
    assert (share, f"{float(r_low):.4f}", r_high) == ("0.0952", "0.0255", "0.356")
    assert STATA.splitlines()[9] == "0.0952 0.0163 0.2612"
