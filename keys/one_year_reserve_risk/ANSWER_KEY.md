# Answer key: One-year risk of the chain-ladder reserves (Merz and Wuthrich)

What is known about this method from sources that do not depend on who wrote the code under
test. If on these examples the code gives a number that is not here, it is wrong until someone
shows otherwise. The number of another convention is not wrong, but say which one it follows.

## Published example 1: Triangle of Merz and Wuthrich (2008)

Cumulative claims, one line per origin year: 2202584 3210449 3468122 3545070 3621627 3644636 3669012 3674511 3678633 | 2350650 3553023 3783846 3840067 3865187 3878744 3898281 3902425 | 2321885 3424190 3700876 3798198 3854755 3878993 3898825 | 2171487 3165274 3395841 3466453 3515703 3548422 | 2140328 3157079 3399262 3500520 3585812 | 2290664 3338197 3550332 3641036 | 2148216 3219775 3428335 | 2143728 3158581 | 2144738.

| Output | Published value |
| --- | --- |
| `reserve` | 0.000, 4377.670, 9347.477, 28392.406, 51444.021, 111811.123, 187084.178, 411864.225, 1433505.008 |
| `std_err` | 0.0000, 566.1744, 1486.5603, 3923.0986, 9722.8598, 28442.6216, 20954.2870, 28119.3180, 53320.8210 |
| `total_std_err` | 81080.5468 |

Source: M. Merz and M. V. Wuthrich (2008), Modelling the claims development result for solvency purposes, CAS E-Forum, Fall 2008, table 4, https://www.casact.org/pubs/forum/08fforum/21merz_wuetrich.pdf. The decimals are those of the R package ChainLadder, https://mages.github.io/ChainLadder/reference/CDR.html

## Where right answers part

What this key follows. The error of estimating the factors is in it, and the last variance parameter comes from Mack's own rule, the smallest of three. The terms of higher order are left out, as in the article: with them, the total of the example changes from the seventh digit on.

Others are accepted too, and give other numbers. Say which one you follow, and tell whoever uses the result that there are others.

1. **The last variance parameter from a straight line through the logarithms of the others.** `CDR` of the R package ChainLadder does it, unless `MackChainLadder` was told otherwise. On example 1 it gives `std_err` 0, 1577.582, 1668.957, 3984.068, 9748.463, 28451.95, 20966.04, 28127.86, 53325.35; `total_std_err` 81336.66.

### What to write in each program

We ran the calls of R on the published examples.

| Program | As it is | Follows | To follow another |
| --- | --- | --- | --- |
| R, ChainLadder | `CDR(MackChainLadder(triangle))` | 1 | This key: `est.sigma = "Mack"` |

## Laws: true for any data

1. Multiplying the triangle by a constant multiplies every output by it.
2. If every origin year develops by exactly the same factors, the reserves are exact and every standard error is 0.
3. In a triangle of four years, let f and s be the factors and variance parameters of Mack's method, and q = s / f**2. The second year has one step to go: its `std_err` is its ultimate times sqrt(q[2] (1 / C[1, 2] + 1 / C[0, 2])), as in Mack's method. The third has two: sqrt(q[1] (1 / C[2, 1] + 1 / (C[0, 1] + C[1, 1])) + w q[2] / C[0, 2]) times its ultimate, with w = C[1, 2] / (C[0, 2] + C[1, 2]). Rows and columns are counted from 0.
4. The oldest year has `reserve` 0 and `std_err` 0. The other reserves share factors, so `total_std_err` lies between the square root of the sum of the squared `std_err` and their plain sum.
