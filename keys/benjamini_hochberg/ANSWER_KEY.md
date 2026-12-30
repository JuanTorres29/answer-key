# Answer key: Benjamini-Hochberg adjusted p-values

What is known about this method from sources that do not depend on who wrote the code under
test. If on these examples the code gives a number that is not here, it is wrong until someone
shows otherwise. The number of another convention is not wrong, but say which one it follows.

## Published example 1: The fifteen comparisons of the original article, section 3.2

p-values 0.0001, 0.0004, 0.0019, 0.0095, 0.0201, 0.0278, 0.0298, 0.0344, 0.0459, 0.3240, 0.4262, 0.5719, 0.6528, 0.7590, 1.0000.

| Output | Published value |
| --- | --- |
| hypotheses with `adjusted` <= 0.05 | 4 |

Source: Y. Benjamini and Y. Hochberg (1995), Controlling the false discovery rate, J. R. Statist. Soc. B 57(1), p. 295: the four hypotheses with the smallest p-values are rejected at q = 0.05

## Where right answers part

What this key follows. The adjusted p-value is the smallest q at which the rule of the article rejects, as in R, scipy and statsmodels.

Others are accepted too, and give other numbers. Say which one you follow, and tell whoever uses the result that there are others.

1. **The procedure of Benjamini and Yekutieli, for tests that depend on one another in any way.** It is `BY` in `p.adjust` of R and `fdr_by` in statsmodels. On example 1 it gives hypotheses with `adjusted` <= 0.05 3.

## Laws: true for any data

1. `adjusted` restates the rule of the article. Sort the m p-values, find the largest i with p(i) <= i q / m and reject the i smallest: those are exactly the hypotheses with `adjusted` <= q, for every q.
2. `adjusted` keeps the order of the p-values, is never below them, and the largest p-value stays as it was.
3. If all p-values are equal, `adjusted` returns them unchanged.
4. Reordering the input only reorders the output.
