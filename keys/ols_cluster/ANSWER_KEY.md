# Answer key: Least squares with standard errors clustered by group

What is known about this method from sources that do not depend on who wrote the code under
test. If on these examples the code gives a number that is not here, it is wrong until someone
shows otherwise. The number of another convention is not wrong, but say which one it follows.

## Published example 1: Petersen's test data, clustered by firm

5,000 rows, 500 firms over 10 years. y on a constant and x (in that order).
The data are in `petersen.csv`, with columns firm, year, x, y.

| Output | Published value |
| --- | --- |
| `coef` | 0.0297, 1.0348 |
| `std_err` | 0.0670, 0.0506 |

Source: M. Petersen, Test data for programming standard errors, https://www.kellogg.northwestern.edu/faculty/petersen/htm/papers/se/test_data.htm

## Published example 2: Petersen's test data, clustered by year

The same rows and regression, clustered by year.
The data are in `petersen.csv`, with columns firm, year, x, y.

| Output | Published value |
| --- | --- |
| `coef` | 0.0297, 1.0348 |
| `std_err` | 0.0234, 0.0334 |

Source: The same page.

## Where right answers part

What this key follows. With the factor G / (G - 1) (N - 1) / (N - K), as in Stata, in statsmodels and in the R package sandwich.

Others are accepted too, and give other numbers. Say which one you follow, and tell whoever uses the result that there are others.

1. **No factor for few groups.** linearmodels does it, and so does `ivreg2` in Stata, unless told otherwise. On example 2 it gives `std_err` 0.02218437, 0.03167234.

### What to write in each program

We ran the calls of R and Python on the published examples. What is said of Stata comes from the manual. What is said of reghdfe and ivreg2 comes from what their authors publish. For `regress` we also compared it with [what Stata 18 gave](https://github.com/JuanTorres29/answer-key/tree/main/stata18) on other data.

| Program | As it is | Follows | To follow another |
| --- | --- | --- | --- |
| R, sandwich | `vcovCL(fit, cluster = g)` | This key | 1: `type = "HC0", cadjust = FALSE` |
| R, fixest | `feols(y ~ x, data, cluster = ~g)` | This key | 1: `ssc = ssc(K.adj = FALSE, G.adj = FALSE)` |
| Python, statsmodels | `OLS(y, X).fit(cov_type="cluster", cov_kwds={"groups": g})` | This key | 1: `cov_kwds={"groups": g, "use_correction": False}` |
| Python, linearmodels | `IV2SLS(y, X, None, None).fit(cov_type="clustered", clusters=g)` | 1 | This key: `debiased=True` |
| Stata | `regress y x, vce(cluster g)` | This key | 1: no option |
| Stata, reghdfe | `reghdfe y x, vce(cluster g)` | This key | 1: no option |
| Stata, ivreg2 | `ivreg2 y x, cluster(g)` | 1 | This key: `small` |

With fixed effects there is one more choice. When each of them lies inside one group (one for each person, with the errors grouped by person or by something larger), programs differ on whether they count in K. `xtreg, fe`, `xtdidregress` and `reghdfe` in Stata, `feols` and `felm` in R and pyfixest in Python leave them out, as [Cameron and Miller](https://doi.org/10.3368/jhr.50.2.317) recommend. `areg` and `didregress` in Stata count them, and so do `lm` in R and statsmodels when each one goes in as a dummy. The coefficient is the same. On made-up data of 500 counties over five years, Stata 18 gave an error of 0.0058 with `xtdidregress` and of 0.0065 with `didregress`. With two rows for each person, the second is 1.41 times the first. To leave them out in statsmodels, multiply the error by sqrt((N - K) / (N - K + F)), where F is the number of fixed effects inside the groups, less 1. statsmodels also counts a column that repeats another, and R and Stata drop it.

After a logit, `vce(cluster g)` in Stata and `vcovCL` in R multiply by G / (G - 1) only, and statsmodels and `feglm` by (N - 1) / (N - K) too.

## Laws: true for any data

1. If every observation is its own group, `std_err` is White's heteroskedasticity-robust standard error times sqrt(N / (N - K)).
2. Regressing on a constant alone, with groups of the same size, `std_err` is the standard deviation (G - 1) of the group means divided by sqrt(G).
3. Replacing y by a y + b x, with a > 0, multiplies `std_err` by a and turns the coefficient of x into a coef + b.
