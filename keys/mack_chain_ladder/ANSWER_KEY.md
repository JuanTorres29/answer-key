# Answer key: Chain-ladder reserves with Mack's standard errors

What is known about this method from sources that do not depend on who wrote the code under
test. If on these examples the code gives a number that is not here, it is wrong until someone
shows otherwise. The number of another convention is not wrong, but say which one it follows.

## Published example 1: Triangle of Taylor and Ashe (1983), in Mack's own article

Cumulative claims, one line per origin year: 357848 1124788 1735330 2218270 2745596 3319994 3466336 3606286 3833515 3901463 | 352118 1236139 2170033 3353322 3799067 4120063 4647867 4914039 5339085 | 290507 1292306 2218525 3235179 3985995 4132918 4628910 4909315 | 310608 1418858 2195047 3757447 4029929 4381982 4588268 | 443160 1136350 2128333 2897821 3402672 3873311 | 396132 1333217 2180715 2985752 3691712 | 440832 1288463 2419861 3483130 | 359480 1421128 2864498 | 376686 1363294 | 344014.

| Output | Published value |
| --- | --- |
| `reserve` of years 2 to 10, in thousands | 95, 470, 710, 985, 1419, 2178, 3920, 4279, 4626 |
| `std_err` of years 2 to 10, as a percentage of the reserve | 80, 26, 19, 27, 29, 26, 22, 23, 29 |
| sum of all reserves, in thousands | 18681 |
| `total_std_err` as a percentage of that sum | 13 |

Source: T. Mack (1993), Distribution-free calculation of the standard error of chain ladder reserve estimates, ASTIN Bulletin 23(2), tables 1 to 3, https://www.casact.org/library/astin/vol23no2/213.pdf

## Published example 2: Triangle of the Reinsurance Association of America

Cumulative claims, one line per origin year: 5012 8269 10907 11805 13539 16181 18009 18608 18662 18834 | 106 4285 5396 10666 13782 15599 15496 16169 16704 | 3410 8992 13873 16141 18735 22214 22863 23466 | 5655 11555 15766 21266 23425 26083 27067 | 1092 9565 15836 22169 25955 26180 | 1513 6445 11702 12935 15852 | 557 4020 10946 12314 | 1351 6947 13112 | 3133 5395 | 2063.

| Output | Published value |
| --- | --- |
| `reserve` | 0, 154, 617, 1636, 2747, 3649, 5435, 10907, 10650, 16339 |
| `std_err` | 0, 206, 623, 747, 1469, 2002, 2209, 5358, 6333, 24566 |
| sum of all reserves | 52135.23 |
| `total_std_err` | 26909.01 |

Source: Guide of the R package ChainLadder, output of MackChainLadder(RAA, est.sigma = "Mack"), https://cran.r-project.org/web/packages/ChainLadder/vignettes/ChainLadder.html

## Where right answers part

What this key follows. The last variance parameter by Mack's own rule, the smallest of three.

Others are accepted too, and give other numbers. Say which one you follow, and tell whoever uses the result that there are others.

1. **The last variance parameter from a straight line through the logarithms of the others.** ChainLadder in R and chainladder in Python do it, unless told otherwise. On example 2 it gives `std_err` 0, 142.9317, 592.1483, 712.8539, 1452.09, 1994.988, 2203.838, 5354.341, 6331.543, 24565.78; `total_std_err` 26880.74.

### What to write in each program

We ran the calls of R and Python on the published examples.

| Program | As it is | Follows | To follow another |
| --- | --- | --- | --- |
| R, ChainLadder | `MackChainLadder(triangle)` | 1 | This key: `est.sigma = "Mack"` |
| Python, chainladder | `MackChainladder().fit(Development().fit_transform(triangle))` | 1 | This key: `sigma_interpolation="mack"` |

## Laws: true for any data

1. Multiplying the triangle by a constant multiplies every output by it.
2. If every origin year develops by exactly the same factors, the reserves are exact and every standard error is 0.
3. The second oldest year has one factor to go. With A and B the last two cells of the oldest year, C the latest cell of the second oldest and s the variance parameter of the last development year, its `reserve` is C (B / A - 1) and its `std_err` is sqrt(s C (1 + C / A)).
4. The oldest year has `reserve` 0 and `std_err` 0. The other reserves share factors, so `total_std_err` lies between the square root of the sum of the squared `std_err` and their plain sum.
