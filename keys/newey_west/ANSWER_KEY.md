# Answer key: Least squares with Newey-West standard errors

What is known about this method from sources that do not depend on who wrote the code under
test. If on these examples the code gives a number that is not here, it is wrong until someone
shows otherwise. The number of another convention is not wrong, but say which one it follows.

## Published example 1: Computer usage (Stata's idle2), 3 lags

30 periods in time order. usr on a constant and idle (in that order).
The data are in `idle2.csv`, with columns period, usr, idle.

| Output | Published value |
| --- | --- |
| `coef` | 23.13483, -0.2281501 |
| `std_err` | 6.327031, 0.0690927 |

Source: Stata Time-Series Reference Manual, newey, example 2, https://www.stata.com/manuals/tsnewey.pdf

## Where right answers part

What this key follows. The weights of Bartlett, the lags that it is given and the factor N / (N - K), as `newey` in Stata.

Others are accepted too, and give other numbers. Say which one you follow, and tell whoever uses the result that there are others.

1. **No factor N / (N - K).** statsmodels and linearmodels do it, unless told otherwise. On example 1 it gives `std_err` 6.112493, 0.06674994.
2. **What each period inherits from the one before is taken out first, and no factor.** `NeweyWest` of the R package sandwich does it, unless told otherwise. If nobody gives it the lags, it also picks them. On example 1 it gives `std_err` 6.86728, 0.07465578.

### What to write in each program

We ran the calls of R and Python on the published examples. What is said of Stata comes from the manual. For `newey` we also compared it with [what Stata 18 gave](https://github.com/JuanTorres29/answer-key/tree/main/stata18) on other data.

| Program | As it is | Follows | To follow another |
| --- | --- | --- | --- |
| R, sandwich | `NeweyWest(fit, lag = 3)` | 2 | 1: `prewhite = FALSE`. This key: `prewhite = FALSE, adjust = TRUE` |
| Python, statsmodels | `OLS(y, X).fit(cov_type="HAC", cov_kwds={"maxlags": 3})` | 1 | This key: `cov_kwds={"maxlags": 3, "use_correction": True}`. 2: no option |
| Python, linearmodels | `IV2SLS(y, X, None, None).fit(cov_type="kernel", bandwidth=3)` | 1 | This key: `debiased=True`. 2: no option |
| Stata | `newey y x, lag(3)` | This key | 1 and 2: no option |

## Laws: true for any data

1. With 0 lags, `std_err` is White's heteroskedasticity-robust standard error times sqrt(N / (N - K)).
2. Reversing the order of the periods changes nothing.
3. Regressing on a constant alone with 3 lags, `std_err` is sqrt((c0 + 2 (0.75 c1 + 0.5 c2 + 0.25 c3)) / (N (N - 1))), where cj is the sum of e[t] e[t - j] and e are the deviations from the mean.
4. Replacing y by a y + b x, with a > 0, multiplies `std_err` by a and turns the coefficient of x into a coef + b.
