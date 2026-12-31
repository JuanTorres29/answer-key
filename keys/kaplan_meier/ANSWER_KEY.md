# Answer key: Kaplan-Meier survival curve with Greenwood standard errors

What is known about this method from sources that do not depend on who wrote the code under
test. If on these examples the code gives a number that is not here, it is wrong until someone
shows otherwise. The number of another convention is not wrong, but say which one it follows.

## Published example 1: Remission of leukemia on 6-MP (Freireich et al., 1963)

Weeks in remission of 21 patients; `+` marks those still in remission: 6, 6, 6, 6+, 7, 9+, 10, 10+, 11+, 13, 16, 17+, 19+, 20+, 22, 23, 25+, 32+, 32+, 34+, 35+.

| Output | Published value |
| --- | --- |
| `time` | 6, 7, 10, 13, 16, 22, 23 |
| `survival` | 0.8571, 0.8067, 0.7529, 0.6902, 0.6275, 0.5378, 0.4482 |
| `std_err` | 0.0764, 0.0869, 0.0963, 0.1068, 0.1141, 0.1282, 0.1346 |

Source: G. Rodriguez, Kaplan-Meier (output of Stata), https://grodri.github.io/demography/kaplanmeier. N. Reid prints the same numbers from R, https://www.utstat.toronto.edu/reid/sta410/survivalR.pdf

## Where right answers part

What this key follows. The error is that of the curve itself, by Greenwood's formula, as Stata and the `summary` of R print it.

Others are accepted too, and give other numbers. Say which one you follow, and tell whoever uses the result that there are others.

1. **The error of the logarithm of the curve, and not of the curve.** `survfit` of R keeps it in `std.err`, and its `summary` prints that of the curve. On example 1 it gives `std_err` 0.08908708, 0.1077635, 0.1279644, 0.1547599, 0.1817733, 0.2384346, 0.3003072.

The 95% interval of the curve is a choice too. `survfit` in R works it out on the logarithm of the curve. `sts list` in Stata and `PROC LIFETEST` in SAS work it out on the logarithm of minus that logarithm. In the placebo group of the same trial, the curve at week 17 is 0.0952. Its interval is 0.0255 to 0.356 in R and 0.0163 to 0.2612 in Stata, and [one page prints both](https://grodri.github.io/demography/kaplanmeier). Both are right. In R, `conf.type = "log-log"` gives that of Stata. Say which one you give. The curve is not in the middle of either, so before you call the interval of somebody else wrong, try both.

## Laws: true for any data

1. Without censoring, `survival` at t is S, the share of subjects whose time is longer than t, and `std_err` is exactly sqrt(S (1 - S) / n).
2. Entering every subject twice leaves `survival` as it was and divides `std_err` by sqrt(2).
3. Changing the unit of time changes neither `survival` nor `std_err`.
