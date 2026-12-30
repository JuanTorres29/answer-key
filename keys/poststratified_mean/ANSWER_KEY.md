# Answer key: Mean of a one-stage cluster sample, post-stratified

What is known about this method from sources that do not depend on who wrote the code under
test. If on these examples the code gives a number that is not here, it is wrong until someone
shows otherwise. The number of another convention is not wrong, but say which one it follows.

## Published example 1: Academic performance of California schools in 2000 (apiclus1)

Score of all 183 schools of 15 school districts, drawn from the 757 districts of the state, post-stratified by type of school. The state has 4,421 schools of type E, 755 of type H and 1,018 of type M.
The data are in `schools_by_district_and_type.csv`, with columns district, school_type, score, students.

| Output | Published value |
| --- | --- |
| `mean` | 642.31 |
| `std_err` | 23.921 |

Source: Reference output of the R package survey 4.5 (tests/testoutput/api.Rout.saved), https://cran.r-project.org/package=survey

## Published example 2: Students of the same schools

The same sample. The totals are for the state: 6,194 schools times the mean.
The data are in `schools_by_district_and_type.csv`, with columns district, school_type, score, students.

| Output | Published value |
| --- | --- |
| 6194 `mean` | 3680893 |
| 6194 `std_err` | 406293 |

Source: The same output.

## Where right answers part

What this key follows. The error comes from the deviations around the mean of each post-stratum, with the correction for having sampled much of the population, as in the R package survey.

Others are accepted too, and give other numbers. Say which one you follow, and tell whoever uses the result that there are others.

1. **The new weights taken for the weights of the design.** It happens when a program gets the weights and not the post-strata. On example 1 it gives `std_err` 23.96732.
2. **No correction for having sampled much of the population.** Survey programs do it when nobody tells them how many clusters there are. On example 1 it gives `std_err` 24.16106.
3. **The deviations keep the weights that the sample had before it was adjusted.** It is in textbooks (Särndal, Swensson and Wretman, 1992, expression 7.9.9), and it does worse when the sample came out uneven (Valliant, 2004). On example 1 it gives `std_err` 35.04454.

## Laws: true for any data

1. `mean` is the average of the means of the sampled units of each post-stratum, weighted by the sizes of the post-strata in the population.
2. Adding to y a constant for each post-stratum adds to `mean` the population average of those constants and leaves `std_err` as it was.
3. With a single post-stratum, `mean` is the average of the sampled units and `std_err` is sqrt((1 - n / N) n / (n - 1) S) / M, where S is the sum over the n clusters of the squared sum of the deviations of their units from the mean, and M is the number of sampled units.
