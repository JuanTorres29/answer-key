# Answer key: Mean of a stratified random sample

What is known about this method from sources that do not depend on who wrote the code under
test. If on these examples the code gives a number that is not here, it is wrong until someone
shows otherwise. The number of another convention is not wrong, but say which one it follows.

## Published example 1: Academic performance of California schools in 2000 (apistrat)

Score of 200 schools sampled by type. Schools of each type in the state: E 4421, H 755, M 1018.
The data are in `schools_by_type.csv`, with columns school_type, score.

| Output | Published value |
| --- | --- |
| `mean` | 662.29 |
| `std_err` | 9.4089 |

Source: Reference output of the R package survey 4.5 (tests/testoutput/api.Rout.saved), https://cran.r-project.org/package=survey

## Where right answers part

What this key follows. With the correction for having sampled much of the population.

Others are accepted too, and give other numbers. Say which one you follow, and tell whoever uses the result that there are others.

1. **No correction for having sampled much of the population.** Survey programs do it when nobody tells them the size of the strata. On example 1 it gives `std_err` 9.536132.

## Laws: true for any data

1. If every unit of the population is in the sample, `mean` is the plain average and `std_err` is 0.
2. With a single stratum, `std_err` is sqrt((1 - n / N) s2 / n), where s2 is the variance (n - 1) of the sample.
3. If every stratum is sampled at the same rate, `mean` is the plain average of the sample.
