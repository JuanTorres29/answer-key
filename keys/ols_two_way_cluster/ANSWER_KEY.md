# Answer key: Least squares with standard errors clustered in two ways

What is known about this method from sources that have nothing to do with the code under
test. If the code and this key disagree, the code is wrong until someone shows otherwise.

## Published example 1: Petersen's test data, clustered by firm and by year

5,000 rows, 500 firms over 10 years. y on a constant and x (in that order).
The data are in `petersen.csv`, with columns firm, year, x, y.

| Output | Published value |
| --- | --- |
| `coef` | 0.0297, 1.0348 |
| `std_err` | 0.0651, 0.0536 |

Source: M. Petersen, Test data for programming standard errors, https://www.kellogg.northwestern.edu/faculty/petersen/htm/papers/se/test_data.htm

## Laws: true for any data

1. Exchanging the two groupings changes nothing.
2. If the second grouping leaves every observation alone, the result is that of clustering by the first. Regressing on a constant alone, with groups of the same size, `std_err` is then the standard deviation (G - 1) of the group means divided by sqrt(G).
3. Regressing on a constant alone a full table of A rows and B columns, grouped by row and by column, `std_err` is sqrt(sa / A + sb / B - s / (A B)), where sa, sb and s are the variances (n - 1) of the row means, of the column means and of all the values.
4. Replacing y by a y + b x, with a > 0, multiplies `std_err` by a and turns the coefficient of x into a coef + b.
