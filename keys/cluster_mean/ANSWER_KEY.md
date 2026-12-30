# Answer key: Mean of a one-stage cluster sample

What is known about this method from sources that do not depend on who wrote the code under
test. If on these examples the code gives a number that is not here, it is wrong until someone
shows otherwise. The number of another convention is not wrong, but say which one it follows.

## Published example 1: Academic performance of California schools in 2000 (apiclus1)

Score of all 183 schools of 15 school districts, drawn from the 757 districts of the state.
The data are in `schools_by_district.csv`, with columns district, score.

| Output | Published value |
| --- | --- |
| `mean` | 644.17 |
| `std_err` | 23.542 |

Source: Reference output of the R package survey 4.5 (tests/testoutput/api.Rout.saved), https://cran.r-project.org/package=survey

## Where right answers part

What this key follows. The mean is the sum of what was seen over the number of units, and its error comes from the clusters, with the correction for having sampled much of the population.

Others are accepted too, and give other numbers. Say which one you follow, and tell whoever uses the result that there are others.

1. **No correction for having sampled much of the population.** Survey programs do it when nobody tells them how many clusters there are. On example 1 it gives `std_err` 23.77901.

## Laws: true for any data

1. If every cluster has a single unit, `std_err` is sqrt((1 - n / N) s2 / n), where s2 is the variance (n - 1) of the units.
2. If every cluster of the population is in the sample, `std_err` is 0.
3. If all clusters have the same size, `mean` is the average of the cluster means and `std_err` is sqrt((1 - n / N) s2 / n), where s2 is the variance (n - 1) of the cluster means.
