# Answer key: Log-rank test of two groups

What is known about this method from sources that do not depend on who wrote the code under
test. If on these examples the code gives a number that is not here, it is wrong until someone
shows otherwise. The number of another convention is not wrong, but say which one it follows.

## Published example 1: 6-MP against placebo (Freireich et al., 1963)

Weeks in remission; `+` marks those still in remission. 6-MP: 6, 6, 6, 6+, 7, 9+, 10, 10+, 11+, 13, 16, 17+, 19+, 20+, 22, 23, 25+, 32+, 32+, 34+, 35+. Placebo, all relapsed: 1, 1, 2, 2, 3, 4, 4, 5, 5, 8, 8, 8, 8, 11, 11, 12, 12, 15, 17, 22, 23. The label `6-MP` sorts first.

| Output | Published value |
| --- | --- |
| `observed` | 9 |
| `expected` | 19.3 |
| `statistic` | 16.7929 |
| `p_value` | 0.0000417 |

Source: Statistic: T. O'Brien, First survival analysis handout (output of SAS), https://webpages.math.luc.edu/~tobrien/courses/newab/SurviveHO1.pdf. The rest: N. Reid, STA 410 (output of R), https://www.utstat.toronto.edu/reid/sta410/survivalR.pdf

## Where right answers part

What this key follows. The variance is the hypergeometric one, as in R, SAS, lifelines, statsmodels and scikit-survival.

Others are accepted too, and give other numbers. Say which one you follow, and tell whoever uses the result that there are others.

1. **The short form for hand calculation, the sum of (observed - expected)**2 / expected over the groups.** Textbooks use it because it is quick. R prints its two terms next to the statistic. On example 1 it gives `statistic` 15.23285; `p_value` 9.503581e-05.

## Laws: true for any data

1. Swapping the two labels leaves `statistic` and `p_value` unchanged. The `observed` of both groups add up to all the events, and so do the `expected`.
2. If all events happen at one same time and nobody has left before, `statistic` is (n - 1) / n times Pearson's chi-square, without continuity correction, of the 2 x 2 table of group by event.
3. Only the order of the times matters: an increasing transformation of time leaves every output unchanged.
4. Two identical groups give `statistic` 0 and `p_value` 1.
