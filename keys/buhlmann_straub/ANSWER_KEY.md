# Answer key: Buhlmann-Straub credibility premiums

What is known about this method from sources that do not depend on who wrote the code under
test. If on these examples the code gives a number that is not here, it is wrong until someone
shows otherwise. The number of another convention is not wrong, but say which one it follows.

## Published example 1: Bodily injury claims in five states (Hachemeister, 1975)

Average claim, one line per state: 1738 1642 1794 2051 2079 2234 2032 2035 2115 2262 2267 2517 | 1364 1408 1597 1444 1342 1675 1470 1448 1464 1831 1612 1471 | 1759 1685 1479 1763 1674 2103 1502 1622 1828 2155 2233 2059 | 1223 1146 1010 1257 1426 1532 1953 1123 1343 1243 1762 1306 | 1456 1499 1609 1741 1482 1572 1606 1735 1607 1573 1613 1690. Number of claims, one line per state: 7861 9251 8706 8575 7917 8263 9456 8003 7365 7832 7849 9077 | 1622 1742 1523 1515 1622 1602 1964 1515 1527 1748 1654 1861 | 1147 1357 1329 1204 998 1077 1277 1218 896 1003 1108 1121 | 407 396 348 341 315 328 352 331 287 384 321 342 | 2902 3172 3046 3068 2693 2910 3275 2697 2663 3017 3242 3425.

| Output | Published value |
| --- | --- |
| `collective` | 1684 |
| `between` | 89639 |
| `within` | 139120026 |

Source: V. Goulet, Credibility theory features of actuar, section 4 (output of R), https://cran.r-project.org/web/packages/actuar/vignettes/credibility.pdf

## Where right answers part

What this key follows. The unbiased estimators of the variances, and a collective premium weighted by credibility, as the R package actuar does unless told otherwise.

Others are accepted too, and give other numbers. Say which one you follow, and tell whoever uses the result that there are others.

1. **A collective premium weighted by volume, and not by credibility.** The open textbook Loss Data Analytics starts with it. The premiums then do not add up to what was paid. On example 1 it gives `collective` 1865.404.
2. **The variance between groups by iteration (Bichsel and Straub).** It is `method = "iterative"` in the R package actuar. On example 1 it gives `collective` 1688.895; `between` 64366.51.

### What to write in each program

We ran the calls of R on the published examples.

| Program | As it is | Follows | To follow another |
| --- | --- | --- | --- |
| R, actuar | `cm(~group, data, ratios = r1:r12, weights = w1:w12)` | This key | 2: `method = "iterative"`. 1: no option |

## Laws: true for any data

1. Multiplying the average claims by c multiplies `collective` and `premium` by c and both variances by c**2, and leaves `credibility` unchanged.
2. Multiplying every weight by c multiplies `within` by c and leaves the other outputs unchanged.
3. The premiums collect what was paid: the sum over groups of volume times `premium` equals the sum of weight times average claim.
4. With all weights equal to 1 and T periods, `within` is the average of the groups' variances (T - 1), `between` is the variance of the group means (groups - 1) minus within / T, and every `credibility` is T / (T + within / between).
