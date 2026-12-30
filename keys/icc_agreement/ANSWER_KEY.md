# Answer key: Intraclass correlation for absolute agreement, two-way random effects

What is known about this method from sources that do not depend on who wrote the code under
test. If on these examples the code gives a number that is not here, it is wrong until someone
shows otherwise. The number of another convention is not wrong, but say which one it follows.

## Published example 1: Six subjects scored by four judges (Shrout and Fleiss, 1979)

One line per subject: 9 2 5 8 | 6 1 3 2 | 8 4 6 8 | 7 1 2 6 | 10 5 6 9 | 6 2 4 7.

| Output | Published value |
| --- | --- |
| `single` | 0.29 |
| `average` | 0.62 |

Source: D. Howell, Intraclass correlation (output of the R package psych), https://www.uvm.edu/~statdhtx/StatPages/icc/icc-overall.html

## Where right answers part

What this key follows. Two ways and absolute agreement, ICC(2,1) and ICC(2,k) of Shrout and Fleiss, as Stata does unless told otherwise. The raters stand for all raters, and one who always scores higher disagrees.

Others are accepted too, and give other numbers. Say which one you follow, and tell whoever uses the result that there are others.

1. **Consistency, ICC(3,1) and ICC(3,k): it forgives a rater who always scores higher.** SPSS does it, unless told otherwise. It is the option `consistency` in Stata. On example 1 it gives `single` 0.7148407; `average` 0.9093155.
2. **One way, ICC(1,1) and ICC(1,k): each subject has other raters.** `icc` of the R package irr does it, unless told otherwise. On example 1 it gives `single` 0.1657418; `average` 0.4427971.

### What to write in each program

We ran the calls of R on the published examples. What is said of Stata and SPSS comes from the manual.

| Program | As it is | Follows | To follow another |
| --- | --- | --- | --- |
| R, irr | `icc(ratings)` | 2 | This key: `model = "twoway", type = "agreement"`. 1: `model = "twoway", type = "consistency"` |
| Stata | `icc score subject judge` | This key | 1: `consistency`. 2: `icc score subject` |
| SPSS | `RELIABILITY /VARIABLES=j1 j2 j3 j4 /ICC.` | 1 | This key: `/ICC=MODEL(RANDOM) TYPE(ABSOLUTE)`. 2: `/ICC=MODEL(ONEWAY)` |

## Laws: true for any data

1. Multiplying every rating by a constant other than zero, or adding a constant to every rating, changes neither value.
2. Both values are tied by the Spearman-Brown formula: `average` is k `single` / (1 + (k - 1) `single`).
3. If a second rater always gives exactly g points more than the first, `single` is s2 / (s2 + g**2 / 2), where s2 is the variance (n - 1) of the first rater's scores.
4. Raters who agree on every subject give 1 for both values.
