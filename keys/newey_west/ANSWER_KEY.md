# Answer key: Least squares with Newey-West standard errors

What is known about this method from sources that have nothing to do with the code under
test. If the code and this key disagree, the code is wrong until someone shows otherwise.

## Published example 1: Computer usage (Stata's idle2), 3 lags

30 periods in time order. usr on a constant and idle (in that order).
The data are in `idle2.csv`, with columns period, usr, idle.

| Output | Published value |
| --- | --- |
| `coef` | 23.13483, -0.2281501 |
| `std_err` | 6.327031, 0.0690927 |

Source: Stata Time-Series Reference Manual, newey, example 2, https://www.stata.com/manuals/tsnewey.pdf

## Laws: true for any data

1. With 0 lags, `std_err` is White's heteroskedasticity-robust standard error times sqrt(N / (N - K)).
2. Reversing the order of the periods changes nothing.
3. Regressing on a constant alone with 3 lags, `std_err` is sqrt((c0 + 2 (0.75 c1 + 0.5 c2 + 0.25 c3)) / (N (N - 1))), where cj is the sum of e[t] e[t - j] and e are the deviations from the mean.
4. Replacing y by a y + b x, with a > 0, multiplies `std_err` by a and turns the coefficient of x into a coef + b.
