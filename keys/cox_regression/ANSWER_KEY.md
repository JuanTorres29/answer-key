# Answer key: Cox regression with Efron's handling of ties

What is known about this method from sources that do not depend on who wrote the code under
test. If on these examples the code gives a number that is not here, it is wrong until someone
shows otherwise. The number of another convention is not wrong, but say which one it follows.

## Published example 1: Remission of leukemia (Freireich et al., 1963; analyzed in Cox, 1972)

Weeks in remission of 42 patients; `+` marks those still in remission. 6-MP: 6, 6, 6, 6+, 7, 9+, 10, 10+, 11+, 13, 16, 17+, 19+, 20+, 22, 23, 25+, 32+, 32+, 34+, 35+. Placebo: 1, 1, 2, 2, 3, 4, 4, 5, 5, 8, 8, 8, 8, 11, 11, 12, 12, 15, 17, 22, 23. One covariate: 1 for 6-MP and 0 for placebo.

| Output | Published value |
| --- | --- |
| `coef` | -1.572125 |
| `std_err` | 0.4124 |
| `lr_statistic` | 16.35 |

Source: G. Rodriguez, Cox proportional hazards with two groups (stcox with the option efron, and coxph of R), https://grodri.github.io/survival/cox

## Where right answers part

What this key follows. Efron's way with ties, as R and lifelines do unless told otherwise.

Others are accepted too, and give other numbers. Say which one you follow, and tell whoever uses the result that there are others.

1. **Breslow's way with ties.** Stata, SAS, statsmodels and scikit-survival do it, unless told otherwise. On example 1 it gives `coef` -1.509191; `std_err` 0.4095644; `lr_statistic` 15.21086.
2. **Cox's own way with ties, for time that comes in steps.** It is `ties = "exact"` in R, `exactp` in Stata and `TIES=DISCRETE` in SAS. On example 1 it gives `coef` -1.628244; `std_err` 0.4331313; `lr_statistic` 16.25236.
3. **Every order of those who are tied counts.** It is `exactm` in Stata and `TIES=EXACT` in SAS. On example 1 it gives `coef` -1.598191; `std_err` 0.4216473; `lr_statistic` 16.51457.

### What to write in each program

We ran the calls of R and Python on the published examples. What is said of SAS and Stata comes from the manual.

| Program | As it is | Follows | To follow another |
| --- | --- | --- | --- |
| R, survival | `coxph(Surv(time, event) ~ x)` | This key | 1: `ties = "breslow"`. 2: `ties = "exact"`. 3: no option |
| Python, lifelines | `CoxPHFitter().fit(table, "time", "event")` | This key | 1, 2 and 3: no option |
| Python, statsmodels | `PHReg(time, x, status=event).fit()` | 1 | This key: `ties="efron"`. 2 and 3: no option |
| Python, scikit-survival | `CoxPHSurvivalAnalysis().fit(X, y)` | 1 | This key: `ties="efron"`. 2 and 3: no option |
| SAS | `PROC PHREG; MODEL time*event(0) = x;` | 1 | This key: `TIES=EFRON`. 2: `TIES=DISCRETE`. 3: `TIES=EXACT` |
| Stata | `stcox x` | 1 | This key: `efron`. 2: `exactp`. 3: `exactm` |

## Laws: true for any data

1. Only the order of the times matters: any increasing change of the unit of time leaves everything as it was.
2. Replacing a covariate x by c x + d, with c > 0, divides `coef` and `std_err` by c and leaves `lr_statistic` as it was.
3. With one covariate and no tied times, let m and v be the mean and the variance of the covariate among those at risk at an event, weighted by exp(coef x). The sum over the events of x - m, with x that of the subject who had the event, is 0, and `std_err` is one over the square root of the sum of the v.
