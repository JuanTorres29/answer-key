# Standard errors of Stata, in R

When a paper ran in Stata and somebody checks it in R, the coefficients agree and the standard errors may not,
with no mistake on either side: each program follows its own convention. These calls give the standard errors
of Stata. [A program](https://github.com/JuanTorres29/answer-key/blob/main/r/stata18.R) runs them all and
compares each one, to nine digits, with
[what Stata 18 gave](https://github.com/JuanTorres29/answer-key/tree/main/stata18). We do not have Stata:
those are the outputs that another project, StatsPAI, keeps for its tests.

| In Stata | In R, the same standard errors | The usual call in R | What that one gives |
| --- | --- | --- | --- |
| `regress y x, vce(robust)` | `feols(y ~ x, data, vcov = "hetero")`, or `vcovHC(lm(y ~ x, data), type = "HC1")` | `vcovHC(lm(y ~ x, data))` | HC3: 0.82% larger |
| `regress y x, vce(cluster g)` | `feols(y ~ x, data, cluster = ~g)`, or `vcovCL(lm(y ~ x, data), cluster = ~g)` | The same | The same |
| `regress y x, vce(cluster g h)`, since Stata 18 | `feols(y ~ x, data, cluster = ~g + h, ssc = ssc(G.df = "conventional"))` | The same call without `ssc` | One factor for the three parts: 2.2% larger |
| `reghdfe y x, noabsorb vce(cluster g h)` | `feols(y ~ x, data, cluster = ~g + h)` | `vcovCL(lm(y ~ x, data), cluster = ~g + h)` | A factor for each part: 0.68% larger |
| `xtreg y x, fe vce(robust)` | `feols(y ~ x \| id, data, cluster = ~id, fixef.rm = "none")` | `vcov = "hetero"` in place of `cluster = ~id` | HC1, with no groups: 2.4% smaller |
| `xtreg y x, fe vce(cluster g)` | `feols(y ~ x \| id, data, cluster = ~g, fixef.rm = "none")` | `vcovCL(lm(y ~ x + factor(id), data), cluster = ~g)` | `sqrt((N - K) / (N - K - F + 1))` times: 9.5% larger with N = 540, K = 3 and F = 90 |
| `reghdfe y x, absorb(id) vce(cluster g)` | `feols(y ~ x \| id, data, cluster = ~g)` | The same as in the row above | The same as in the row above |
| `areg y x, absorb(id) vce(cluster g)` | `vcovCL(lm(y ~ x + factor(id), data), cluster = ~g)`, or `feols(y ~ x \| id, data, cluster = ~g, ssc = ssc(K.fixef = "full"), fixef.rm = "none")` | `feols(y ~ x \| id, data, cluster = ~g)` | `sqrt((N - K - F + 1) / (N - K))` times: 6.7% smaller with N = 1,200, K = 3 and F = 156 |
| `logit y x, vce(cluster g)` | `vcovCL(glm(y ~ x, binomial, data), cluster = ~g)` | `feglm(y ~ x, data, binomial, cluster = ~g)` | `sqrt((N - 1) / (N - K))` times: 0.42% larger with N = 240 and K = 3 |
| `ivregress 2sls y (x = z), vce(robust)` | `feols(y ~ 1 \| x ~ z, data, vcov = "hetero", ssc = ssc(K.adj = FALSE))` | The same call without `ssc`, which is Stata with `small` | `sqrt(N / (N - K))` times: 0.7% larger with N = 360 and K = 5 |
| `ivregress 2sls y (x = z), vce(cluster g)` | `feols(y ~ 1 \| x ~ z, data, cluster = ~g, ssc = ssc(K.adj = FALSE, G.adj = FALSE))` | The same call without `ssc`, which is Stata with `small` | `sqrt(G / (G - 1) * (N - 1) / (N - K))` times: 5% larger with N = 360, K = 5 and G = 12 |
| `newey y x, lag(4)` | `NeweyWest(lm(y ~ x, data), lag = 4, prewhite = FALSE, adjust = TRUE)` | `NeweyWest(lm(y ~ x, data), lag = 4)` | It whitens first: 4.4% larger |

N is the number of rows, K that of coefficients with the constant, F that of fixed effects of `id`, and G that
of groups of `g`. Each percentage is of the standard error that moves the most, on the data where Stata ran
that command, so two rows cannot be compared. On other data it can be much more: when each fixed effect has two
rows, the standard errors of `areg` are 1.41 times those of `xtreg`.

`feols` and `feglm` are in fixest (here 0.14.2: before 0.14 some options had other names). The others are in
sandwich (3.1-3), and give the variances: the standard errors are the square roots of the diagonal. Each fixed effect of
`id` lies inside one group of `g`. `fixef.rm = "none"` matters only when some effect has a single row: xtreg and
areg count those rows, and fixest and reghdfe leave them out. On the data where we could compare it, leaving
them out makes the standard errors 0.2% larger.

**With estimatr** (2.1), which the same program compares, `lm_robust` with `se_type = "stata"` gives the standard errors of `regress`, and those of
`areg` if the effects go in `fixed_effects`. For a paper that ran `xtreg, fe` or `reghdfe` with clusters, they are
the ones that come out 9.5% larger. `iv_robust` with `se_type = "stata"` gives `ivregress` with `small`. Without
`small`, it takes `"HC0"`, or `"CR0"` with clusters. If you say nothing, both give CR2 with clusters and HC2
without them.

**The p-values follow a convention too.** After `ivregress` without `small`, and after `logit`, Stata takes them
from the normal. After `regress`, `areg` and `xtreg, fe` with clusters, it takes them from the t with G - 1
degrees of freedom, and with two groupings the smaller G counts. `feols` uses that t with instruments as well:
with 12 groups, the critical value at 5% is 2.20 and not 1.96. After `lm`, `coeftest` uses N - K unless you give it
`df = G - 1`. For Stata this comes from the manuals of
[ivregress](https://www.stata.com/manuals/rivregress.pdf) and
[regress](https://www.stata.com/manuals/rregress.pdf): the outputs that we have bring no p-values.

`stcox` needs `ties = "breslow"` in `coxph`, and the intervals of `sts` need `conf.type = "log-log"` in
`survfit`: see [the key of Cox](cox_regression/ANSWER_KEY.md) and
[that of Kaplan-Meier](kaplan_meier/ANSWER_KEY.md).

This page is [CC0](LICENSE), like the rest of the key: copy it where you need it.
