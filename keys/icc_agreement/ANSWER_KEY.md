# Answer key: Intraclass correlation for absolute agreement, two-way random effects

What is known about this method from sources that have nothing to do with the code under
test. If the code and this key disagree, the code is wrong until someone shows otherwise.

## Published example 1: Six subjects scored by four judges (Shrout and Fleiss, 1979)

One line per subject: 9 2 5 8 | 6 1 3 2 | 8 4 6 8 | 7 1 2 6 | 10 5 6 9 | 6 2 4 7.

| Output | Published value |
| --- | --- |
| `single` | 0.29 |
| `average` | 0.62 |

Source: D. Howell, Intraclass correlation (output of the R package psych), https://www.uvm.edu/~statdhtx/StatPages/icc/icc-overall.html

## Laws: true for any data

1. Multiplying every rating by a constant other than zero, or adding a constant to every rating, changes neither value.
2. Both values are tied by the Spearman-Brown formula: `average` is k `single` / (1 + (k - 1) `single`).
3. If a second rater always gives exactly g points more than the first, `single` is s2 / (s2 + g**2 / 2), where s2 is the variance (n - 1) of the first rater's scores.
4. Raters who agree on every subject give 1 for both values.
