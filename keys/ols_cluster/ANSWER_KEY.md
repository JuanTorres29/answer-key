# Answer key: Least squares with standard errors clustered by group

What is known about this method from sources that have nothing to do with the code under
test. If the code and this key disagree, the code is wrong until someone shows otherwise.

## Published example 1: Petersen's test data, clustered by firm

5,000 rows, 500 firms over 10 years. y on a constant and x (in that order).
The data are in `petersen.csv`, with columns firm, year, x, y.

| Output | Published value |
| --- | --- |
| `coef` | 0.0297, 1.0348 |
| `std_err` | 0.0670, 0.0506 |

Source: M. Petersen, Test data for programming standard errors, https://www.kellogg.northwestern.edu/faculty/petersen/htm/papers/se/test_data.htm

## Published example 2: Petersen's test data, clustered by year

The same rows and regression, clustered by year.
The data are in `petersen.csv`, with columns firm, year, x, y.

| Output | Published value |
| --- | --- |
| `coef` | 0.0297, 1.0348 |
| `std_err` | 0.0234, 0.0334 |

Source: The same page.

## Where right answers part

What this key follows. With the factor G / (G - 1) (N - 1) / (N - K), as in Stata, in statsmodels and in the R package sandwich.

Others are accepted too, and give other numbers. Say which one you follow.

1. **No factor for few groups.** linearmodels does it, unless told otherwise. On example 2 it gives `std_err` 0.02218437, 0.03167234.

## Laws: true for any data

1. If every observation is its own group, `std_err` is White's heteroskedasticity-robust standard error times sqrt(N / (N - K)).
2. Regressing on a constant alone, with groups of the same size, `std_err` is the standard deviation (G - 1) of the group means divided by sqrt(G).
3. Replacing y by a y + b x, with a > 0, multiplies `std_err` by a and turns the coefficient of x into a coef + b.
