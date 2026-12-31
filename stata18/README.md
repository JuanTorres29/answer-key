# What Stata 18 gave

We do not have Stata. What the key says of its commands comes from the manual, and from what the authors of
the other commands publish. The authors of [StatsPAI](https://github.com/brycewang-stanford/StatsPAI) do
have it, and their tests keep the data and what Stata 18 gave. Here are the results that we found for the
commands that cluster the errors, and for `newey`. All of them agree with the key to nine digits.

| In Stata 18 | What the key says that it does | Rows and groups |
| --- | --- | --- |
| [`regress y d x1 x2 x3, vce(cluster g)`](https://github.com/brycewang-stanford/StatsPAI/blob/0f1a33a5b4b56e3062f26eed6c11e23b5e95da18/tests/stata_parity/option_parity/92_vce_menu.do) | One factor, G / (G - 1) (N - 1) / (N - K) | 360 rows, 12 groups |
| [`regress y x1 x2, vce(cluster a b)`](https://github.com/brycewang-stanford/StatsPAI/blob/0f1a33a5b4b56e3062f26eed6c11e23b5e95da18/tests/test_b6_regress_twoway_cluster_df.py), with weights and without | Each of the three parts with its own factor | 600 rows, 25 and 8 groups |
| [`reghdfe y x, noabsorb vce(cluster g1 g2)`](https://github.com/brycewang-stanford/StatsPAI/blob/0f1a33a5b4b56e3062f26eed6c11e23b5e95da18/tests/stata_parity/54_twoway_cluster.do) | One factor for the three parts, that of the grouping with fewer groups | 4,000 rows, 40 and 50 groups |
| [`ivreg2 y x1 x2 x3 (d = z1 z2), cluster(g yr) small`](https://github.com/brycewang-stanford/StatsPAI/blob/0f1a33a5b4b56e3062f26eed6c11e23b5e95da18/tests/stata_parity/option_parity/92_vce_menu.do) | The same one factor | 360 rows, 12 and 9 groups |
| [`ivreg2 y x1 x2 x3 (d = z1 z2), cluster(g yr)`](https://github.com/brycewang-stanford/StatsPAI/blob/0f1a33a5b4b56e3062f26eed6c11e23b5e95da18/tests/reference_parity/_fixtures/_generate_iv_twoway_Stata.do) | No factor | The same rows |
| [`newey y d x1 x2 x3, lag(4)`](https://github.com/brycewang-stanford/StatsPAI/blob/0f1a33a5b4b56e3062f26eed6c11e23b5e95da18/tests/stata_parity/option_parity/92_vce_menu.do) | The factor N / (N - K) | The same rows, in the order of `t` |

`gave.csv` has the standard errors of Stata. [The test in Python](../tests/test_stata18.py) compares them with
statsmodels and with the functions of the key, and [the one in R](../r/stata18.R) with fixest and sandwich,
called as the key says.

One thing came out that was not in the key. In the second row, with eight groups in one of the groupings, the
sum of the three parts has an eigenvalue below 0. Stata sets it to 0, as its manual says. reghdfe, cgmreg
and fixest do so too, sandwich when you ask for it with `fix = TRUE`, and statsmodels and cluster2 do not.

What is said of cluster2 and cgmreg, and of reghdfe and ivreg2 with one grouping, is not here: it comes from
their code or their help.

The data and the numbers are copied from StatsPAI, with [its license](LICENSE).
