# Answer key: Mean of a one-stage cluster sample

What is known about this method from sources that have nothing to do with the code under
test. If the code and this key disagree, the code is wrong until someone shows otherwise.

## Published example 1: Academic performance of California schools in 2000 (apiclus1)

Score of all 183 schools of 15 school districts, drawn from the 757 districts of the state.
The data are in `schools_by_district.csv`, with columns district, score.

| Output | Published value |
| --- | --- |
| `mean` | 644.17 |
| `std_err` | 23.542 |

Source: Reference output of the R package survey 4.5 (tests/testoutput/api.Rout.saved), https://cran.r-project.org/package=survey

## Laws: true for any data

1. If every cluster has a single unit, `std_err` is sqrt((1 - n / N) s2 / n), where s2 is the variance (n - 1) of the units.
2. If every cluster of the population is in the sample, `std_err` is 0.
3. If all clusters have the same size, `mean` is the average of the cluster means and `std_err` is sqrt((1 - n / N) s2 / n), where s2 is the variance (n - 1) of the cluster means.
