# Answer key: Kaplan-Meier survival curve with Greenwood standard errors

What is known about this method from sources that have nothing to do with the code under
test. If the code and this key disagree, the code is wrong until someone shows otherwise.

## Published example 1: Remission of leukaemia on 6-MP (Freireich et al., 1963)

Weeks in remission of 21 patients; `+` marks those still in remission: 6, 6, 6, 6+, 7, 9+, 10, 10+, 11+, 13, 16, 17+, 19+, 20+, 22, 23, 25+, 32+, 32+, 34+, 35+.

| Output | Published value |
| --- | --- |
| `time` | 6, 7, 10, 13, 16, 22, 23 |
| `survival` | 0.8571, 0.8067, 0.7529, 0.6902, 0.6275, 0.5378, 0.4482 |
| `std_err` | 0.0764, 0.0869, 0.0963, 0.1068, 0.1141, 0.1282, 0.1346 |

Source: G. Rodriguez, Kaplan-Meier (output of Stata), https://grodri.github.io/demography/kaplanmeier. N. Reid prints the same numbers from R, https://www.utstat.toronto.edu/reid/sta410/survivalR.pdf

## Laws: true for any data

1. Without censoring, `survival` at t is S, the share of subjects whose time is longer than t, and `std_err` is exactly sqrt(S (1 - S) / n).
2. Entering every subject twice leaves `survival` as it was and divides `std_err` by sqrt(2).
3. Changing the unit of time changes neither `survival` nor `std_err`.
