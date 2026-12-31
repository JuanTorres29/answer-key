# When the coefficient is right and the standard error is not

Benjamin Kohler, David Zollikofer, Johanna Einsiedler, Alexander Hoyle and Elliott Ash had seven systems redo
the tables of 48 published papers, which people had already found reproducible through the work of the
[Institute for Replication](https://www.i4replication.org). The systems got the methods and the data, not the code of the authors, and
they wrote Python ([paper](https://arxiv.org/abs/2604.21965)). Everything that came out is
[on Zenodo](https://zenodo.org/records/22070275), under CC BY 4.0. [The plan](PLAN.md) was written before
opening it.

These are my calculations, and the authors of the study have not checked them. **No paper is wrong here:** each
number that they print is right, and so is the standard error of the system, under another convention.

## How many

We keep the places where the paper prints a coefficient with its standard error, the system gives both, and
the coefficient is the printed one: rounded to the decimals that the paper prints, it is the same number. The
standard error is judged by the same rule.

| System | Coefficient right | Standard error not the printed one |
| --- | ---: | ---: |
| Claude Opus 4.6, Claude Code | 524 | 109 (21%) |
| GPT-5.3-Codex, Codex | 413 | 153 (37%) |
| GPT-5.4, Codex | 625 | 150 (24%) |
| GPT-5.4, OpenCode | 582 | 128 (22%) |
| GPT-5.4, SWE-agent | 175 | 75 (43%) |
| GLM-5, OpenCode | 187 | 76 (41%) |
| GLM-5, SWE-agent | 221 | 92 (42%) |
| All | 2,727 | 783 (29%) |

## One factor

A small-sample correction multiplies every standard error of a regression by the same number. So we divide each
standard error of a column by the printed one, and look at whether one number fits in all.

Of the 402 columns with a wrong standard error, 197 have a single coefficient and cannot be tested. In 125 of
the other 205, in 15 papers, one factor fits. Luck would give 62 if we draw the standard errors from other
columns of the same paper and system, which often share the convention, and 21 if we draw them from other
papers. So passing the test proves little by itself. We count only the columns in which we read the
command of the paper and the code of the system.

## The columns that we read

| Paper and columns | The paper | The system | Systems | Factor | Errors | Right as they came | Right with the factor |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| [10.1086/714778](https://doi.org/10.1086/714778), Table 2, column 4 | `logit, vce(cluster ccode)` in Stata: G / (G - 1) | statsmodels: also (N - 1) / (N - K) | 4 | 1.013 | 44 | 28 | 44 |
| The same, column 5 | The same | The same | 4 | 1.017 | 44 | 19 | 44 |
| [10.1017/s0003055421000691](https://doi.org/10.1017/s0003055421000691) (Bisbee and Honig), Table 3, columns 1 to 3 | `felm` in R, with the districts as fixed effects and as groups: they do not count in K | One dummy for each district, and they count | 4 | 1.125 | 24 | 0 | 24 |
| [10.1111/ajps.12646](https://doi.org/10.1111/ajps.12646), Table 1, columns 3, 6 and 9 | `felm`, with municipalities that lie inside the regions: they do not count | They count | 1 | 1.415 | 6 | 0 | 6 |
| [10.1093/ej/ueab065](https://doi.org/10.1093/ej/ueab065), Table 3, columns 1 to 4 | `reghdfe` in Stata, with the countries as fixed effects and as groups: they do not count | One dummy for each country, and they count | 3 | 1.017 | 48 | 21 | 48 |
| [10.1111/ajps.12614](https://doi.org/10.1111/ajps.12614), Table 1, column 1 | Weighted standard deviations, with N - 1 | With N | 4 | 0.998 | 81 | 50 | 81 |

In these six rows, from five papers, 129 standard errors that were wrong become the printed ones. The last row
is of standard deviations, which the tables of the study keep in the same place: they are 31 of the 129. Four
of the 24 in the third row need one thing more. GLM-5 in OpenCode wrote them with three decimals, so we allow
for that rounding too.

- **The first two factors come from what the paper prints,** N and K. The next three also need the number of
  fixed effects, which the paper does not print. For the second paper, 419 to 424 districts fit, and the logs
  of the systems say 424: with 2,019 rows and 3 slopes, the factor is the square root of 2,016 / 1,592. For the
  third, 12,766 to 12,900 municipalities fit, and the logs say 12,821. For the fourth, 184 to 209 countries
  fit. The file has 222, before leaving out the rows with missing data.
- **It can move a star.** In the second paper, the coefficients 0.134 (0.050) and -0.016 (0.006) have two. With
  the standard errors of GPT-5.4, 0.0567 and 0.0068, they would have one.
- **The error analysis of the study saw it too.** Of the 1,636 divergences in their file, I found four that name
  this correction. Two are in Table 3 of the second paper, where the analysis blames the paper for not saying
  it. The other two (Table 2 of 10.1111/ajps.12646 and Table 4 of 10.1257/app.20200482) come out as unexplained,
  by the rule in the code of the study. What this adds is the count, and which program does what.

Neither choice about the fixed effects is odd. In Stata, `xtreg, fe` and `reghdfe` leave them out, and `areg`
and `didregress` count them. [Cameron and Miller](https://doi.org/10.3368/jhr.50.2.317) recommend leaving them
out when they lie inside the groups. Both are in [the key](../../keys/ols_cluster/ANSWER_KEY.md), compared with
[what Stata 18 gave](../../stata18).

## A repeated column

In Table 2 of 10.1093/ej/ueab065 both sides of each border are of the same language family. Three systems put
in one dummy for the family of each side, so every dummy went in twice. statsmodels counts all the columns in
K, also the repeated ones, and Stata drops them. That makes 26 standard errors of the first five columns about
3.5% larger. The paper does not print how many families there are: with 101 to 106 of them, all 26 become the
printed ones. It is not a convention, so they are not in the 129.

## What we do not count

One factor also fits in columns where the reason is another. In one paper the table has standard deviations and
the system gave the error of the mean. In another the errors come from random draws. In a third the system used
linearmodels, which has no factor for few groups, and how much that moves each error cannot be worked out
without the data. In the third paper of the table, another system has two of the same errors as Claude, but its
code groups them by municipality and not by region and year, so they are not here. In others there are two or
three coefficients, too few to say.

## To run it again

```
python -I experiment/redone/read.py rpwc_repro_material.zip pairs.csv
python -I experiment/redone/one_factor.py pairs.csv results
python -I experiment/redone/explain.py results/redone_pairs.csv results/redone.csv
```

The first one needs the file of Zenodo. The other two also run with
[`results/redone_pairs.csv`](../../results/redone_pairs.csv), which has the 2,727 pairs. In it the columns and
rows are counted from 0. It comes from the data of Kohler and others, and has their license, CC BY 4.0.
