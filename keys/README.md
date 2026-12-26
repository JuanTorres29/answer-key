# The keys

One per method. The table shows a published number and what another accepted way of doing the
same gives on the same data. [options.csv](options.csv) says what to write in each program to follow
each way. Two lists test an assistant that answers instead of writing code:
[questions.csv](questions.csv) asks about the same facts one by one, and [choices.csv](choices.csv)
has requests in which a good answer says that there was a choice.

| Method | Output | Published | Another way gives | What the other way does |
| --- | --- | ---: | ---: | --- |
| [Kaplan-Meier survival curve with Greenwood standard errors](kaplan_meier/ANSWER_KEY.md) | `std_err` | 0.0764 | 0.08909 | The error of the logarithm of the curve, and not of the curve |
| [Log-rank test of two groups](logrank_test/ANSWER_KEY.md) | `statistic` | 16.7929 | 15.23 | The short form for hand calculation, the sum of (observed - expected)**2 / expected over the groups |
| [Cox regression with Efron's handling of ties](cox_regression/ANSWER_KEY.md) | `coef` | -1.572125 | -1.509 | Breslow's way with ties |
|  | `coef` | -1.572125 | -1.628 | Cox's own way with ties, for time that comes in steps |
|  | `coef` | -1.572125 | -1.598 | Every order of those who are tied counts |
| [Intraclass correlation for absolute agreement, two-way random effects](icc_agreement/ANSWER_KEY.md) | `single` | 0.29 | 0.7148 | Consistency, ICC(3,1) and ICC(3,k): it forgives a rater who always scores higher |
|  | `single` | 0.29 | 0.1657 | One way, ICC(1,1) and ICC(1,k): each subject has other raters |
| [Random-effects meta-analysis, DerSimonian and Laird](random_effects/ANSWER_KEY.md) | `mean` | 0.3582 | 0.3604 | Restricted maximum likelihood for the variance between studies |
|  | `mean` | 0.3582 | 0.366 | The variance between studies of Paule and Mandel |
|  | `std_err` | 0.1052 | 0.09021 | The error of Hartung and Knapp, from how far the studies fall from the average |
| [Mantel-Haenszel common odds ratio, Robins-Breslow-Greenland interval](mantel_haenszel/ANSWER_KEY.md) | `odds_ratio` | 0.9046968 | 1.105 | The groups compared the other way round |
| [Mean of a stratified random sample](stratified_mean/ANSWER_KEY.md) | `std_err` | 9.4089 | 9.536 | No correction for having sampled much of the population |
| [Mean of a one-stage cluster sample](cluster_mean/ANSWER_KEY.md) | `std_err` | 23.542 | 23.78 | No correction for having sampled much of the population |
| [Mean of a one-stage cluster sample, post-stratified](poststratified_mean/ANSWER_KEY.md) | `std_err` | 23.921 | 23.97 | The new weights taken for the weights of the design |
|  | `std_err` | 23.921 | 24.16 | No correction for having sampled much of the population |
|  | `std_err` | 23.921 | 35.04 | The deviations keep the weights that the sample had before it was adjusted |
| [Least squares with standard errors clustered by group](ols_cluster/ANSWER_KEY.md) | `std_err` | 0.0234 | 0.02218 | No factor for few groups |
| [Least squares with standard errors clustered in two ways](ols_two_way_cluster/ANSWER_KEY.md) | `std_err` | 0.0651 | 0.06807 | One factor for the three parts, that of the grouping with fewer groups |
|  | `std_err` | 0.0651 | 0.06457 | No factor for few groups |
| [Least squares with Newey-West standard errors](newey_west/ANSWER_KEY.md) | `std_err` | 6.327031 | 6.112 | No factor N / (N - K) |
|  | `std_err` | 6.327031 | 6.867 | What each period inherits from the one before is taken out first, and no factor |
| [Chain-ladder reserves with Mack's standard errors](mack_chain_ladder/ANSWER_KEY.md) | `std_err` | 206 | 142.9 | The last variance parameter from a straight line through the logarithms of the others |
| [One-year risk of the chain-ladder reserves (Merz and Wuthrich)](one_year_reserve_risk/ANSWER_KEY.md) | `std_err` | 566.1744 | 1578 | The last variance parameter from a straight line through the logarithms of the others |
| [Buhlmann-Straub credibility premiums](buhlmann_straub/ANSWER_KEY.md) | `collective` | 1684 | 1865 | A collective premium weighted by volume, and not by credibility |
|  | `collective` | 1684 | 1689 | The variance between groups by iteration (Bichsel and Straub) |
| [Benjamini-Hochberg adjusted p-values](benjamini_hochberg/ANSWER_KEY.md) | hypotheses with `adjusted` <= 0.05 | 4 | 3 | The procedure of Benjamini and Yekutieli, for tests that depend on one another in any way |
