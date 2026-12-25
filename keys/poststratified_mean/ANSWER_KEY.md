# Answer key: Mean of a one-stage cluster sample, post-stratified

What is known about this method from sources that have nothing to do with the code under
test. If the code and this key disagree, the code is wrong until someone shows otherwise.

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

## Laws: true for any data

1. `mean` is the average of the means of the sampled units of each post-stratum, weighted by the sizes of the post-strata in the population.
2. Adding to y a constant for each post-stratum adds to `mean` the population average of those constants and leaves `std_err` as it was.
3. With a single post-stratum, `mean` is the average of the sampled units and `std_err` is sqrt((1 - n / N) n / (n - 1) S) / M, where S is the sum over the n clusters of the squared sum of the deviations of their units from the mean, and M is the number of sampled units.
