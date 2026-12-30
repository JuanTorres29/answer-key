# Answer key: Random-effects meta-analysis, DerSimonian and Laird

What is known about this method from sources that do not depend on who wrote the code under
test. If on these examples the code gives a number that is not here, it is wrong until someone
shows otherwise. The number of another convention is not wrong, but say which one it follows.

## Published example 1: Six studies of Borenstein et al. (2009), chapter 14

Effects 0.09452437, 0.27735640, 0.36654635, 0.66438510, 0.46180798, 0.18516464. Variances 0.03294729, 0.03070488, 0.04987975, 0.01051408, 0.04266460, 0.02342033.

| Output | Published value |
| --- | --- |
| `mean` | 0.3582 |
| `std_err` | 0.1052 |
| `tau2` | 0.0373 |
| `q` | 12.0033 |
| `i2` | 58.34 |

Source: W. Viechtbauer, Introduction to Meta-Analysis with metafor (output of R), https://wviechtb.github.io/meta_analysis_books/borenstein2009.html

## Where right answers part

What this key follows. The variance between studies of DerSimonian and Laird.

Others are accepted too, and give other numbers. Say which one you follow, and tell whoever uses the result that there are others.

1. **Restricted maximum likelihood for the variance between studies.** metafor in R and `meta` in Stata do it, unless told otherwise. On example 1 it gives `mean` 0.3603854; `std_err` 0.1008428; `tau2` 0.03210686.
2. **The variance between studies of Paule and Mandel.** statsmodels does it, unless told otherwise. On example 1 it gives `mean` 0.3659704; `std_err` 0.09224128; `tau2` 0.02271291.
3. **The error of Hartung and Knapp, from how far the studies fall from the average.** PyMARE does it, unless told otherwise. It goes with any variance between studies, and here with that of this key: `test = "knha"` in metafor, `se(khartung)` in Stata, and `sd_eff_w_re_hksj` in what statsmodels returns. Its interval takes the t distribution, with one degree of freedom less than the number of studies. On example 1 it gives `std_err` 0.09021428.

### What to write in each program

We ran the calls of R and Python on the published examples. What is said of Stata comes from the manual.

| Program | As it is | Follows | To follow another |
| --- | --- | --- | --- |
| R, metafor | `rma(yi, vi)` | 1 | This key: `method = "DL"`. 2: `method = "PM"` |
| Python, statsmodels | `combine_effects(effect, variance)` | 2 | This key: `method_re="dl"`. 1: no option |
| Stata | `meta summarize` | 1 | This key: `random(dlaird)`. 2: `random(ebayes)` |

Careful with `method_re="dl"` in statsmodels 0.12 to 0.15.0. When the studies differ less than chance alone would make them differ, the variance between studies of this method is 0, and there it comes out negative. `sd_eff_w_re` is then wrong, nine times in ten too small, or nan, and as a rule nothing warns of it. Look at `tau2`: if it is below 0, the right answer is that of the fixed effect, `mean_effect_fe` and `sd_eff_w_fe`. It was [reported and corrected](https://github.com/statsmodels/statsmodels/issues/10520) in October 2026, and on 25 December there was still no version with the correction.

## Laws: true for any data

1. If every study reports the same effect, `mean` is that effect, `tau2` and `q` are 0 and `std_err` is 1 / sqrt(sum(1 / v)).
2. If every variance equals v and the k effects have a larger variance s2 (k - 1), `mean` is the plain average, `tau2` is s2 - v, `std_err` is sqrt(s2 / k) and `i2` is 100 (1 - v / s2).
3. Multiplying the effects by c and the variances by c**2 multiplies `mean` and `std_err` by c and `tau2` by c**2, and leaves `q` and `i2` unchanged.
