# Answer key: Least squares with standard errors clustered in two ways

What is known about this method from sources that do not depend on who wrote the code under
test. If on these examples the code gives a number that is not here, it is wrong until someone
shows otherwise. The number of another convention is not wrong, but say which one it follows.

## Published example 1: Petersen's test data, clustered by firm and by year

5,000 rows, 500 firms over 10 years. y on a constant and x (in that order).
The data are in `petersen.csv`, with columns firm, year, x, y.

| Output | Published value |
| --- | --- |
| `coef` | 0.0297, 1.0348 |
| `std_err` | 0.0651, 0.0536 |

Source: M. Petersen, Test data for programming standard errors, https://www.kellogg.northwestern.edu/faculty/petersen/htm/papers/se/test_data.htm

## Where right answers part

What this key follows. The variance by the first grouping, plus that by the second, minus that by both at once, each with its own factor G / (G - 1) (N - 1) / (N - K), as in `regress` of Stata since version 18, in `cluster2` of Petersen and in statsmodels.

Others are accepted too, and give other numbers. Say which one you follow, and tell whoever uses the result that there are others.

1. **One factor for the three parts, that of the grouping with fewer groups.** `reghdfe` in Stata does it. fixest in R and pyfixest do it too, unless told otherwise. On example 1 it gives `std_err` 0.06806695, 0.05529739.
2. **No factor for few groups.** linearmodels does it, and so does `ivreg2` in Stata, unless told otherwise. On example 1 it gives `std_err` 0.06456752, 0.05245446.

### What to write in each program

We ran the calls of R and Python on the published examples. What is said of Stata comes from the manual. What is said of cluster2, cgmreg, reghdfe and ivreg2 comes from what their authors publish. For `regress`, `reghdfe` and `ivreg2` we also compared it with [what Stata 18 gave](https://github.com/JuanTorres29/answer-key/tree/main/stata18) on other data.

| Program | As it is | Follows | To follow another |
| --- | --- | --- | --- |
| R, sandwich | `vcovCL(fit, cluster = data.frame(g, h))` | This key | 2: `type = "HC0", cadjust = FALSE`. 1: no option |
| R, fixest | `feols(y ~ x, data, cluster = ~g + h)` | 1 | This key: `ssc = ssc(G.df = "conventional")`. 2: `ssc = ssc(K.adj = FALSE, G.adj = FALSE)` |
| Python, statsmodels | `OLS(y, X).fit(cov_type="cluster", cov_kwds={"groups": g_and_h})` | This key | 2: `cov_kwds={"groups": g_and_h, "use_correction": False}`. 1: no option |
| Python, linearmodels | `IV2SLS(y, X, None, None).fit(cov_type="clustered", clusters=g_and_h)` | 2 | This key: `debiased=True`. 1: no option |
| Python, pyfixest | `feols("y ~ x", data, vcov={"CRV1": "g + h"})` | 1 | This key: `ssc=ssc(G_df="conventional")`. 2: `ssc=ssc(k_adj=False, G_adj=False)` |
| Stata | `regress y x, vce(cluster g h)` | This key | 1 and 2: no option |
| Stata, cluster2 | `cluster2 y x, fcluster(g) tcluster(h)` | This key | 1 and 2: no option |
| Stata, cgmreg | `cgmreg y x, cluster(g h)` | This key | 1 and 2: no option |
| Stata, reghdfe | `reghdfe y x, vce(cluster g h)` | 1 | This key and 2: no option |
| Stata, ivreg2 | `ivreg2 y x, cluster(g h)` | 2 | 1: `small`. This key: no option |

With few groups in one of the groupings, the sum of the three parts can have an eigenvalue below 0. Stata sets it to 0, and so do reghdfe, cgmreg and fixest. In sandwich you add `fix = TRUE`. statsmodels, cluster2 and ivreg2 leave it. On data with eight groups in one of them, one of the errors of statsmodels is 2% smaller than that of Stata. What is left after setting it to 0 can depend on the units of the data. On data with six groups in one of them, `areg` in Stata 18 gave 0.0099 as the error of one variable, and 0.00098 when the other variable was multiplied by 1,000. reghdfe divides each variable by its standard deviation first, so a change of units does not move its errors. When this happens, say so with the result.

## Laws: true for any data

1. Exchanging the two groupings changes nothing.
2. If the second grouping leaves every observation alone, the result is that of clustering by the first. Regressing on a constant alone, with groups of the same size, `std_err` is then the standard deviation (G - 1) of the group means divided by sqrt(G).
3. Regressing on a constant alone a full table of A rows and B columns, grouped by row and by column, `std_err` is sqrt(sa / A + sb / B - s / (A B)), where sa, sb and s are the variances (n - 1) of the row means, of the column means and of all the values.
4. Entering every row twice, in the same groups, leaves `coef` as it was. `std_err` only changes by the square root of what (n - 1) / (n - k) changes, because the pairs of groups are the same ones, now with more rows.
5. Replacing y by a y + b x, with a > 0, multiplies `std_err` by a and turns the coefficient of x into a coef + b.
