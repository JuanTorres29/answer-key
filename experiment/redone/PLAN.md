# When the coefficient is right and the standard error is not

Written on December 31, 2026, before opening the data.

## The question

An assistant redoes a regression from a published paper and gets the coefficient that was printed. How often does it get another standard error? And how often is that other standard error the right one under another convention that people accept?

## The data

Benjamin Kohler, David Zollikofer, Johanna Einsiedler, Alexander Hoyle and Elliott Ash had seven systems redo the tables of 48 papers from the methods and the data, without the original code ([paper](https://arxiv.org/abs/2604.21965)). They published what each system produced on [Zenodo](https://zenodo.org/records/22070275), under CC BY 4.0. More than half of those papers were written in Stata, and the systems write Python.

## What we count

1. **The unit** is one column of one table, redone by one system. If the table has panels, each panel counts apart, because each one is another regression. (Added after seeing how the tables are stored and before running the test.)
2. **A coefficient is right** if the new one, rounded to the digits that the paper printed, is the printed one. A standard error is right by the same rule.
3. We keep the pairs in which the paper prints a standard error, the system gives one and the coefficient is right. Of those, we count how many standard errors are wrong.

## The test

A small-sample factor multiplies every standard error of a regression by the same number. A different kind of standard error, or a different grouping, does not.

So, in every column with two or more right coefficients, we divide each new standard error by the printed one. The printed one was rounded, so each division gives a range and not a number. **If one number fits in all the ranges of the column, and 1 does not, the column differs by one factor.**

## How often luck would do it

With few digits the ranges are wide, and one number may fit by luck. For every column that enters the test we draw the same number of standard errors from other columns of the same paper and system, also with right coefficients, and repeat the test 1,000 times. We report how many columns would pass that way.

## What we will say

- How many standard errors are wrong beside a right coefficient, by system.
- How many columns can be tested, how many differ by one factor, and how many would by luck.
- For the columns that pass, what the code of the system did and what the original did, read one by one. Only those in which the two are conventions that people accept count as such.
- The columns with a single coefficient cannot be tested, and we will say how many they are.

If few pass, we will say that too.

## What changed after the first run

1. Some systems wrote their numbers with three or four decimals, and the first run took them as exact. Now their rounding counts too, like that of the paper. With it one factor fits in 125 columns and not in 120, and luck would give 62 and not 60.
2. Reading the code, we found a cause that is not a convention: a column that the system entered twice. We count it apart.
