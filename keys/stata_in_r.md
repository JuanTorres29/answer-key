# Standard errors of Stata, in R

When a paper ran in Stata and somebody checks it in R, the coefficients agree and the standard errors may not,
with no mistake on either side: each program follows its own convention. These calls give the errors of Stata.
[A program](https://github.com/JuanTorres29/answer-key/blob/main/r/stata18.R) runs them all and
compares each one, to nine digits, with [what Stata 18 gave](https://github.com/JuanTorres29/answer-key/tree/main/stata18).

| In Stata | In R, the same errors | In R, others that are also accepted | How far, on our data |
| --- | --- | --- | --- |
| `regress y x, vce(robust)` | `feols(y ~ x, data, vcov = "hetero")`, or `vcovHC(lm(y ~ x, data), type = "HC1")` | `vcovHC(lm(y ~ x, data))`, which is HC3 | 0.82% larger |
| `regress y x, vce(cluster g)` | `feols(y ~ x, data, cluster = ~g)`, or `vcovCL(lm(y ~ x, data), cluster = ~g)` | | |
| `regress y x, vce(cluster g h)`, since Stata 18 | `feols(y ~ x, data, cluster = ~g + h, ssc = ssc(G.df = "conventional"))` | The same call without `ssc` | 2.2% larger |
| `reghdfe y x, noabsorb vce(cluster g h)` | `feols(y ~ x, data, cluster = ~g + h)` | `vcovCL(lm(y ~ x, data), cluster = ~g + h)` | 0.68% larger |
| `xtreg y x, fe vce(robust)` | `feols(y ~ x \| id, data, cluster = ~id, fixef.rm = "none")` | `vcov = "hetero"` in place of `cluster = ~id` | 2.4% smaller |
| `xtreg y x, fe vce(cluster g)` | `feols(y ~ x \| id, data, cluster = ~g, fixef.rm = "none")` | `vcovCL(lm(y ~ x + factor(id), data), cluster = ~g)` | 9.5% larger |
| `reghdfe y x, absorb(id) vce(cluster g)` | `feols(y ~ x \| id, data, cluster = ~g)` | The same as in the row above | |
| `areg y x, absorb(id) vce(cluster g)` | `vcovCL(lm(y ~ x + factor(id), data), cluster = ~g)`, or `feols(y ~ x \| id, data, cluster = ~g, ssc = ssc(K.fixef = "full"), fixef.rm = "none")` | `feols(y ~ x \| id, data, cluster = ~g)` | 6.7% smaller |
| `logit y x, vce(cluster g)` | `vcovCL(glm(y ~ x, binomial, data), cluster = ~g)` | `feglm(y ~ x, data, binomial, cluster = ~g)` | 0.42% larger |
| `ivregress 2sls y (x = z), vce(robust)` | `feols(y ~ 1 \| x ~ z, data, vcov = "hetero", ssc = ssc(K.adj = FALSE))` | The same call without `ssc`, which is Stata with `small` | 0.7% larger |
| `ivregress 2sls y (x = z), vce(cluster g)` | `feols(y ~ 1 \| x ~ z, data, cluster = ~g, ssc = ssc(K.adj = FALSE, G.adj = FALSE))` | The same call without `ssc`, which is Stata with `small` | 5% larger |
| `newey y x, lag(4)` | `NeweyWest(lm(y ~ x, data), lag = 4, prewhite = FALSE, adjust = TRUE)` | `NeweyWest(lm(y ~ x, data), lag = 4)` | 4.4% larger |

`feols` and `feglm` are in fixest 0.14, where some options have other names than before. The others are in
sandwich, and give the variances: the errors are the square roots of the diagonal. `g` and `h` are the groups,
and each fixed effect of `id` lies inside one group of `g`. `fixef.rm = "none"` matters only when some effect
has a single row: xtreg and areg count those rows, and fixest and reghdfe leave them out. On the data where
we could compare it, leaving them out makes the errors 0.2% larger.

The last column is the farthest of the errors, and other data can take it much farther. When each effect has
two rows, those of `areg` are 1.41 times those of `xtreg`.

`stcox` needs `ties = "breslow"` in `coxph`, and the intervals of `sts` need `conf.type = "log-log"` in
`survfit`: see [the key of Cox](cox_regression/ANSWER_KEY.md) and
[that of Kaplan-Meier](kaplan_meier/ANSWER_KEY.md).
