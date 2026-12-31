# What Stata 18 gave

We do not have Stata. What the key says of its commands comes from the manual, and from what the authors of
the other commands publish. The authors of [StatsPAI](https://github.com/brycewang-stanford/StatsPAI) do
have it, and their tests keep the data and what Stata 18 gave. Here are the results that we found for the
commands that cluster the errors, for `newey` and for some that go with them. All of them agree with the key
to nine digits.

If you have a standard error of Stata and you work in R, start with
[the calls that give the same one](../keys/stata_in_r.md).

## What Stata gave, command by command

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

## With fixed effects inside the groups, and after a logit

| In Stata 18 | What the key says that it does | Rows and groups |
| --- | --- | --- |
| [`xtdidregress (lemp) (d), group(countyreal) time(year)`](https://github.com/brycewang-stanford/StatsPAI/blob/a30769d78d0d9ea23f267732a897221995560296/tests/reference_parity/_fixtures/_generate_didregress_mpdta_Stata.do) | K leaves out the effects of the counties | 2,500 rows, 500 groups |
| [`didregress (lemp) (d), group(countyreal) time(year)`](https://github.com/brycewang-stanford/StatsPAI/blob/a30769d78d0d9ea23f267732a897221995560296/tests/reference_parity/_fixtures/_generate_didregress_mpdta_Stata.do) | K counts them | The same rows |
| [`xtreg l_homicide post unemployrt i.year, fe vce(cluster sid)`](https://github.com/brycewang-stanford/StatsPAI/blob/a30769d78d0d9ea23f267732a897221995560296/tests/reference_parity/_fixtures/_generate_factor_terms_Stata.do) | K leaves out the effects of the states | 550 rows, 50 groups |
| [`reghdfe l_homicide post unemployrt i.year, absorb(sid) vce(cluster sid)`](https://github.com/brycewang-stanford/StatsPAI/blob/a30769d78d0d9ea23f267732a897221995560296/tests/reference_parity/_fixtures/_generate_factor_terms_Stata.do) | The same | The same rows |
| [`logit bb x1 sec0, vce(cluster cl)`](https://github.com/brycewang-stanford/StatsPAI/blob/a30769d78d0d9ea23f267732a897221995560296/tests/reference_parity/_fixtures/_generate_large_mean_control.do) | G / (G - 1), and nothing more | 240 rows, 12 groups |

The counties are made up. The states are those of Cheng and Hoekstra (2013), as StatsPAI keeps them. On the
counties, pyfixest 0.70.1 and `felm` (lfe 3.1.1, with the years as dummies) give what `xtdidregress` gives. We
ran those two by hand, and no test repeats them.

## Robust errors, panels and instruments

| In Stata 18 | What we found that it does | Rows and groups |
| --- | --- | --- |
| [`regress y x1 x2, vce(robust)`](https://github.com/brycewang-stanford/StatsPAI/blob/a30769d78d0d9ea23f267732a897221995560296/tests/reference_parity/_fixtures/_generate_panel_ssc_stata.do) | The factor N / (N - K), that is, HC1 | 540 rows |
| [`xtreg y x1 x2, fe vce(robust)`](https://github.com/brycewang-stanford/StatsPAI/blob/a30769d78d0d9ea23f267732a897221995560296/tests/reference_parity/_fixtures/_generate_panel_ssc_stata.do) | One group for each panel, and K leaves out the effects | The same rows, 90 panels |
| [`xtreg y x1 x2, fe vce(cluster st)`](https://github.com/brycewang-stanford/StatsPAI/blob/a30769d78d0d9ea23f267732a897221995560296/tests/reference_parity/_fixtures/_generate_panel_ssc_stata.do) | K leaves out the effects | The same rows, 15 groups of panels |
| [`xtreg y x z, fe vce(cluster id)`](https://github.com/brycewang-stanford/StatsPAI/blob/a30769d78d0d9ea23f267732a897221995560296/tests/reference_parity/_fixtures/_generate_xtreg_singletons.do) | The same, and the panels with a single row, 10 of its 60, count too | 190 rows |
| [`reghdfe y x1 x2, absorb(firm year) vce(cluster firm)`](https://github.com/brycewang-stanford/StatsPAI/blob/a30769d78d0d9ea23f267732a897221995560296/tests/reference_parity/_fixtures/_generate_panel_glmm_stata.do) | K leaves out the effects of the firms. Those with a single row, 6 of its 156, go out first | 1,200 rows |
| [`areg y x1 x2, absorb(firm) vce(cluster firm)`](https://github.com/brycewang-stanford/StatsPAI/blob/a30769d78d0d9ea23f267732a897221995560296/tests/reference_parity/_fixtures/_generate_option_values_panel_Stata.do) | K counts the effects of the firms, and all the rows stay | The same rows |
| [`ivregress 2sls y x1 x2 x3 (d = z1 z2), vce(robust)`](https://github.com/brycewang-stanford/StatsPAI/blob/a30769d78d0d9ea23f267732a897221995560296/tests/stata_parity/option_parity/92_vce_menu.do) | No factor | 360 rows |
| [`ivregress 2sls y x1 x2 x3 (d = z1 z2), vce(robust) small`](https://github.com/brycewang-stanford/StatsPAI/blob/a30769d78d0d9ea23f267732a897221995560296/tests/stata_parity/option_parity/92_vce_menu.do) | The factor N / (N - K) | The same rows |
| [`ivregress 2sls y x1 x2 x3 (d = z1 z2), vce(cluster g)`](https://github.com/brycewang-stanford/StatsPAI/blob/a30769d78d0d9ea23f267732a897221995560296/tests/stata_parity/option_parity/92_vce_menu.do) | No factor | The same rows, 12 groups |
| [`ivregress 2sls y x1 x2 x3 (d = z1 z2), vce(cluster g) small`](https://github.com/brycewang-stanford/StatsPAI/blob/a30769d78d0d9ea23f267732a897221995560296/tests/stata_parity/option_parity/92_vce_menu.do) | One factor, G / (G - 1) (N - 1) / (N - K) | The same rows, 12 groups |

## With few groups in one of the groupings

The sum of the three parts can then have an eigenvalue below 0, and even give a variable a variance below 0.
It happens in the second row above, with eight groups in one of the groupings. Stata sets that eigenvalue
to 0, as its manual says. reghdfe, cgmreg and fixest do so too, sandwich when you ask for it with
`fix = TRUE`, and statsmodels, cluster2 and ivreg2 do not.

What is left after that is not one answer. Here one of the groupings has six groups:

| In Stata 18 | Error of `z` |
| --- | ---: |
| [`areg y x z, absorb(region) vce(cluster mover t)`](https://github.com/brycewang-stanford/StatsPAI/blob/a30769d78d0d9ea23f267732a897221995560296/tests/reference_parity/_fixtures/_generate_multiway_repair.do) | 0.0099 |
| [`areg y big z, absorb(region) vce(cluster mover t)`](https://github.com/brycewang-stanford/StatsPAI/blob/a30769d78d0d9ea23f267732a897221995560296/tests/reference_parity/_fixtures/_generate_multiway_repair.do), where `big` is 1,000 times `x`, plus 5 | 0.00098 |
| [`reghdfe y x z, absorb(region) cluster(mover t) keepsingletons`](https://github.com/brycewang-stanford/StatsPAI/blob/a30769d78d0d9ea23f267732a897221995560296/tests/reference_parity/_fixtures/_generate_multiway_repair.do) | 0.0093 |
| [`ivreg2 y z (x = iv), cluster(mover t) small`](https://github.com/brycewang-stanford/StatsPAI/blob/a30769d78d0d9ea23f267732a897221995560296/tests/reference_parity/_fixtures/_generate_iv_multiway_raw.do) | None, because its variance is -0.0015 |

In the first two rows only the units of `x` change, and the error of `z` becomes ten times smaller: `areg`
sets the eigenvalue to 0 in the units of the data. reghdfe first divides each variable by its standard
deviation, so a change of units does not move it. The data are in `few_groups.csv`.

What is said of cluster2 and cgmreg, and of reghdfe and ivreg2 with one grouping, is not here: it comes from
their code or their help.

The data and the numbers are copied from StatsPAI, with [its license](LICENSE).
