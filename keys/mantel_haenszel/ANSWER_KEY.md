# Answer key: Mantel-Haenszel common odds ratio, Robins-Breslow-Greenland interval

What is known about this method from sources that do not depend on who wrote the code under
test. If on these examples the code gives a number that is not here, it is wrong until someone
shows otherwise. The number of another convention is not wrong, but say which one it follows.

## Published example 1: Admissions to Berkeley in 1973 (Bickel et al., 1975)

One table per department, [[men admitted, women admitted], [men rejected, women rejected]]: [[[512, 89], [313, 19]], [[353, 17], [207, 8]], [[120, 202], [205, 391]], [[138, 131], [279, 244]], [[53, 94], [138, 299]], [[22, 24], [351, 317]]].

| Output | Published value |
| --- | --- |
| `odds_ratio` | 0.9046968 |
| `ci_low` | 0.7719074 |
| `ci_high` | 1.0603298 |

Source: Output of R's mantelhaen.test(UCBAdmissions), printed in https://www.datanovia.com/learn/biostatistics/categorical/cochran-mantel-haenszel-test-in-r

## Where right answers part

What this key follows. The odds ratio of Mantel and Haenszel with the interval of Robins, Breslow and Greenland, as in R and statsmodels. Above one, the first column does more of what is in the first row.

Others are accepted too, and give other numbers. Say which one you follow, and tell whoever uses the result that there are others.

1. **The groups compared the other way round.** It happens when the rows or the columns come in the other order. On example 1 it gives `odds_ratio` 1.105343; `ci_low` 0.9431028; `ci_high` 1.295492.

## Laws: true for any data

1. With a single table, `odds_ratio` is a d / (b c) and `log_std_err` is sqrt(1/a + 1/b + 1/c + 1/d).
2. Swapping the two rows of every table turns `odds_ratio` into its reciprocal, leaves `log_std_err` unchanged and turns the ends of the interval into their reciprocals, in reverse order.
3. Repeating every table four times leaves `odds_ratio` unchanged and halves `log_std_err`.
4. The interval is symmetric on the log scale, 1.959964 standard errors to each side.
