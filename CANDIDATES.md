# Methods that could come next

Fifty-two methods for which a source that anyone can open prints a worked example and its data
can be reached. The number in each row is copied from the source, so it shows that the example is
there. None of them is in the bank yet: a method goes in when its convention is written down, its
laws hold and the function gives every number its source prints.

A number in brackets after another is its standard error. Two numbers in square brackets are an
interval. All the pages were opened on 25 December 2026.

## Time to event

| Method | A number to match | Printed in | Where two right answers part |
| --- | --- | --- | --- |
| Median survival and its interval | 232 [213, 239] | [Stata, `stci`](https://www.stata.com/manuals/ststci.pdf) | Interval on the plain, log or log-log scale |
| Restricted mean survival time | 218.7566 (9.122424) | [Stata, `stci`](https://www.stata.com/manuals/ststci.pdf) | Where the window ends |
| Weighted and stratified log-rank tests | −0.86708453 | [Stata, `sts test`](https://www.stata.com/manuals/stststest.pdf) | The curve used as weight |
| Time in each state with competing risks | 1.323284 (0.1742312) | [R, `survival`, competing risks](https://cran.r-project.org/web/packages/survival/vignettes/compete.pdf) | One minus Kaplan-Meier is another quantity |
| Fine-Gray regression | 1.033206 | [Stata, `stcrreg`](https://www.stata.com/manuals/ststcrreg.pdf) | How censoring is weighted; ties |
| Incidence rate ratio by strata | 1.49571 [1.141183, 1.960377] | [Stata, `epitab`](https://www.stata.com/manuals/repitab.pdf) | Exact, mid-P or normal interval |
| Conditional logistic regression | 0.653363 (0.2875215) | [Stata, `clogit`](https://www.stata.com/manuals/rclogit.pdf) | Several cases in a set: exact or approximate |

## Pooling studies

| Method | A number to match | Printed in | Where two right answers part |
| --- | --- | --- | --- |
| Variance between studies by REML | 0.0754 | [Stata, `meta summarize`](https://www.stata.com/manuals/metametasummarize.pdf) | The estimator: the same ten studies give 0.0481 with DerSimonian and Laird |
| Hartung-Knapp interval | 0.1335309 (0.1215065) | [Stata, `meta summarize`](https://www.stata.com/manuals/metametasummarize.pdf) | Whether its factor may go under one |
| Prediction interval for a new study | [−0.414, 0.681], at 90% | [Stata, `meta summarize`](https://www.stata.com/manuals/metametasummarize.pdf) | Degrees of freedom |
| Meta-regression | −0.0291017 (0.0071953) | [Stata, `meta regress`](https://www.stata.com/manuals/metametaregress.pdf) | The estimator of the variance; z or t |
| Egger's test | 1.83 (0.724) | [Stata, `meta bias`](https://www.stata.com/manuals/metametabias.pdf) | Heterogeneity that multiplies or adds |

## Rates and tables

| Method | A number to match | Printed in | Where two right answers part |
| --- | --- | --- | --- |
| Direct standardization | 0.0161 [0.0156, 0.0166] | [Stata, `dstdize`](https://www.stata.com/manuals/rdstdize.pdf) | Normal or gamma interval |
| Indirect standardization | 0.93 [0.9293, 0.9383] | [Stata, `istdize`](https://www.stata.com/manuals/rdstdize.pdf) | Exact or approximate interval |
| Mantel-Haenszel risk ratio | 1.325555 [0.797907, 2.202132] | [Stata, `epitab`](https://www.stata.com/manuals/repitab.pdf) | The variance |
| Exact odds ratio of one table | 3.238342 [0.7698467, 13.59664], at 90% | [Stata, `epitab`](https://www.stata.com/manuals/repitab.pdf) | Sample or conditional ratio; exact, mid-P or Cornfield |
| Trend in a proportion | z = 1.939 | [Stata, `nptrend`](https://www.stata.com/manuals/rnptrend.pdf) | Variance with n or with n − 1 |
| Symmetry of a square table | 14.87 and 14.78 | [Stata, `symmetry`](https://www.stata.com/manuals/rsymmetry.pdf) | Stuart-Maxwell or Bhapkar |
| Interval for a proportion | [0.0278665, 0.3010336] | [Stata, `ci`](https://www.stata.com/manuals/rci.pdf) | Five formulas in the same page |

## Agreement and accuracy

| Method | A number to match | Printed in | Where two right answers part |
| --- | --- | --- | --- |
| Cohen's kappa, with weights | 0.4728 (0.0694) | [Stata, `kappa`](https://www.stata.com/manuals/rkappa.pdf) | The weights; error with or without agreement |
| Fleiss' kappa | 0.4179 | [Stata, `kappa`](https://www.stata.com/manuals/rkappa.pdf) | The error |
| Cronbach's alpha with missing items | 0.8984 | [Stata, `alpha`](https://www.stata.com/manuals/mvalpha.pdf) | Pairs or complete cases |
| Area under the ROC curve | 0.8932 (0.0307) | [Stata, `roctab`](https://www.stata.com/manuals/rroctab.pdf) | DeLong, Bamber or Hanley |
| Two ROC areas on the same people | 2.31 | [Stata, `roccomp`](https://www.stata.com/manuals/rroccomp.pdf) | DeLong or Hanley and McNeil |
| Brier score and its parts | 0.1828 | [Stata, `brier`](https://www.stata.com/manuals/rbrier.pdf) | How forecasts are grouped |

## Surveys

| Method | A number to match | Printed in | Where two right answers part |
| --- | --- | --- | --- |
| Logistic regression with strata, clusters and weights | 0.9657022 (0.0051511) | [Stata, `svy estimation`](https://www.stata.com/manuals/svysvyestimation.pdf) | Degrees of freedom; strata with one cluster |
| Mean of a part of the population | 0.0193276 (0.0017021) | [Stata, subpopulations](https://www.stata.com/manuals/svysubpopulationestimation.pdf) | Leaving the others out, or giving them weight zero |
| Ratio of two means | 0.9230769 (0.032493) | [Stata, `ratio`](https://www.stata.com/manuals/rratio.pdf) | Linearization or jackknife |
| Calibration to known totals | 10.40552 (0.8560101) | [Stata, calibration](https://www.stata.com/manuals/svycalibration.pdf) | Linear, raking or logit distance |
| Balanced repeated replication | 0.4268116 (0.0008904) | [Stata, `svy brr`](https://www.stata.com/manuals/svysvybrr.pdf) | Around the estimate or around the mean of the replicates |
| Jackknife with strata | 0.8014753 (0.0160281) | [Stata, `svy jackknife`](https://www.stata.com/manuals/svysvyjackknife.pdf) | The same |

## Regression and causal effects

| Method | A number to match | Printed in | Where two right answers part |
| --- | --- | --- | --- |
| Errors for unequal variances, HC1 to HC3 | 0.2461526 (0.069969) | [Stata, `regress`](https://www.stata.com/manuals/rregress.pdf) | The factor: 0.0679238 with HC1 |
| Few clusters: CR2 and Satterthwaite | 7.59 (2.51), 24.58 degrees of freedom | [R, `clubSandwich`](https://cran.r-project.org/web/packages/clubSandwich/vignettes/panel-data-CRVE.html) | The working model |
| Serial correlation with automatic lags | 0.1691 (0.0236) | [R, `sandwich`](https://cran.r-project.org/web/packages/sandwich/vignettes/sandwich.pdf) | Kernel, lags and prewhitening: 0.0168 with four lags |
| Two-stage least squares | 0.0022398 (0.0003284) | [Stata, `ivregress`](https://www.stata.com/manuals/rivregress.pdf) | Dividing by n or by n − k |
| Fixed effects | −0.0051031 (0.0009206) | [Stata, `areg`](https://www.stata.com/manuals/rareg.pdf) | Whether the effects count as parameters |
| Fama-MacBeth | 1.0356 (0.0333) | [Petersen's test data](https://www.kellogg.northwestern.edu/faculty/petersen/htm/papers/se/test_data.htm) | Correction for serial correlation |
| Quantile regression | 17 (18.23213) | [Stata, `qreg`](https://www.stata.com/manuals/rqreg.pdf) | The bandwidth; equal errors or not |
| Negative binomial regression | 0.5939963 (0.2583615) | [Stata, `nbreg`](https://www.stata.com/manuals/rnbreg.pdf) | The dispersion or its inverse; which information matrix |
| Linear mixed model | 6.209896 (0.0390124) | [Stata, `mixed`](https://www.stata.com/manuals/memixed.pdf) | Maximum likelihood or REML |
| Differences in differences | 0.8479879 (0.0321121) | [Stata, `didregress`](https://www.stata.com/manuals/causaldidregress.pdf) | Few groups; degrees of freedom |
| Weights by the inverse probability | −230.6886 (25.81524) | [Stata, `teffects ipw`](https://www.stata.com/manuals/causalteffectsipw.pdf) | Whether the error counts that the weights were estimated |

## Tests by ranks and many comparisons

| Method | A number to match | Printed in | Where two right answers part |
| --- | --- | --- | --- |
| Rank-sum test | z = −1.279 | [Stata, `ranksum`](https://www.stata.com/manuals/rranksum.pdf) | Ties, continuity, exact or not |
| Signed-rank test | z = −1.973 | [Stata, `signrank`](https://www.stata.com/manuals/rsignrank.pdf) | What to do with the zeros |
| Kruskal-Wallis test | 17.062 | [Stata, `kwallis`](https://www.stata.com/manuals/rkwallis.pdf) | Ties: 17.041 without them |
| All pairs after an analysis of variance | −6.161132 [−10.53914, −1.78312] | [Stata, `pwcompare`](https://www.stata.com/manuals/rpwcompare.pdf) | Tukey, Scheffé, Bonferroni |

## Series in time

| Method | A number to match | Printed in | Where two right answers part |
| --- | --- | --- | --- |
| Dickey-Fuller test | −6.936 | [Stata, `dfuller`](https://www.stata.com/manuals/tsdfuller.pdf) | Lags, trend, table of critical values |
| ARIMA | 0.8742288 (0.0545435) | [Stata, `arima`](https://www.stata.com/manuals/tsarima.pdf) | Exact or conditional likelihood; which information matrix |
| Portmanteau test | 31.0396 | [Stata, `wntestq`](https://www.stata.com/manuals/tswntestq.pdf) | Box-Pierce or Ljung-Box |

## Insurance

| Method | A number to match | Printed in | Where two right answers part |
| --- | --- | --- | --- |
| Reserve from a growth curve | 29,707,484 | [Clark (2003)](https://www.casact.org/sites/default/files/database/forum_03fforum_03ff041.pdf) | Where the curve is cut |
| Bornhuetter-Ferguson | 25,609,761 | [Friedland (2010), chapter 9](https://www.casact.org/sites/default/files/2021-03/5_Friedland.pdf) | Reported or paid claims: 27,086,611 with paid |
| Cape Cod | 27,319,090 | [Friedland (2010), chapter 10](https://www.casact.org/sites/default/files/2021-03/5_Friedland.pdf) | Which claims and premiums are brought to today's level |
