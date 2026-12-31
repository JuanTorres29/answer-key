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

## Laws: true for any data

1. If every observation is its own group, `std_err` is White's heteroskedasticity-robust standard error times sqrt(N / (N - K)).
2. Regressing on a constant alone, with groups of the same size, `std_err` is the standard deviation (G - 1) of the group means divided by sqrt(G).
3. Replacing y by a y + b x, with a > 0, multiplies `std_err` by a and turns the coefficient of x into a coef + b.
