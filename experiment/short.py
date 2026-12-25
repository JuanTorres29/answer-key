"""The functions as a researcher in a hurry would ask for them.

The method, the arguments and the names of the outputs, and nothing about conventions. The
full descriptions are the docstrings in `methods/`.
"""

DESCRIPTIONS = {
    "kaplan_meier": '''\
def kaplan_meier(time, event):
    """Kaplan-Meier survival curve.

    time: follow-up time of each subject. event: 1 if it happened, 0 if censored.
    Returns a dict with time (the times with events), survival and std_err.
    """''',
    "logrank_test": '''\
def logrank_test(time, event, group):
    """Log-rank test of two groups.

    time: follow-up time of each subject. event: 1 if it happened, 0 if censored. group: label.
    Returns a dict with observed and expected (events in the first group, by label order),
    statistic and p_value.
    """''',
    "cox_regression": '''\
def cox_regression(time, event, X):
    """Cox proportional hazards regression.

    time: follow-up time of each subject. event: 1 if it happened, 0 if censored. X: covariates,
    one column each.
    Returns a dict with coef, std_err and lr_statistic (likelihood-ratio test of the model).
    """''',
    "icc_agreement": '''\
def icc_agreement(ratings):
    """Agreement between raters, measured with the intraclass correlation.

    ratings: one row per subject and one column per rater.
    Returns a dict with single (reliability of one rater) and average (of the mean of all).
    """''',
    "random_effects": '''\
def random_effects(estimate, variance):
    """Random-effects meta-analysis.

    estimate, variance: effect and sampling variance of each study.
    Returns a dict with mean, std_err, tau2, q and i2 (in percent).
    """''',
    "mantel_haenszel": '''\
def mantel_haenszel(tables):
    """Mantel-Haenszel common odds ratio.

    tables: array of shape (strata, 2, 2), each table [[a, b], [c, d]].
    Returns a dict with odds_ratio, log_std_err, ci_low and ci_high (95%).
    """''',
    "stratified_mean": '''\
def stratified_mean(y, stratum, stratum_size):
    """Population mean from a stratified sample.

    y, stratum: value and stratum of each sampled unit. stratum_size: dict with the number of
    units of each stratum in the population.
    Returns a dict with mean and std_err.
    """''',
    "cluster_mean": '''\
def cluster_mean(y, cluster, clusters_in_population):
    """Population mean per unit from a sample of whole clusters.

    y, cluster: value and cluster of each unit.
    Returns a dict with mean and std_err.
    """''',
    "poststratified_mean": '''\
def poststratified_mean(y, cluster, group, clusters_in_population, group_size):
    """Population mean per unit from a sample of whole clusters, post-stratified.

    y, cluster, group: value, cluster and post-stratum of each unit. group_size: dict with the
    number of units of each post-stratum in the population.
    Returns a dict with mean and std_err.
    """''',
    "ols_cluster": '''\
def ols_cluster(y, X, cluster):
    """Least squares with standard errors clustered by group.

    y, X: outcome and design matrix, with its column of ones. cluster: group of each row.
    Returns a dict with coef and std_err.
    """''',
    "ols_two_way_cluster": '''\
def ols_two_way_cluster(y, X, first, second):
    """Least squares with standard errors clustered in two ways, such as by firm and by year.

    y, X: outcome and design matrix, with its column of ones. first, second: groups of each row.
    Returns a dict with coef and std_err.
    """''',
    "newey_west": '''\
def newey_west(y, X, lags):
    """Least squares with Newey-West standard errors.

    y, X: outcome and design matrix, with its column of ones, in time order.
    Returns a dict with coef and std_err.
    """''',
    "mack_chain_ladder": '''\
def mack_chain_ladder(triangle):
    """Chain-ladder reserves with Mack's standard errors.

    triangle: square array of cumulative claims, origin years in rows and development years in
    columns, with nan in the cells still to come.
    Returns a dict with reserve and std_err (one per origin year) and total_std_err.
    """''',
    "one_year_reserve_risk": '''\
def one_year_reserve_risk(triangle):
    """One-year risk of the chain-ladder reserves, by Merz and Wuthrich.

    triangle: square array of cumulative claims, origin years in rows and development years in
    columns, with nan in the cells still to come.
    Returns a dict with reserve and std_err (of the one-year claims development result), one per
    origin year, and total_std_err.
    """''',
    "buhlmann_straub": '''\
def buhlmann_straub(ratio, weight):
    """Buhlmann-Straub credibility premiums.

    ratio: average claim of each group (rows) in each period (columns). weight: its exposure.
    Returns a dict with collective, within, between, credibility and premium (the last two, one
    per group).
    """''',
    "benjamini_hochberg": '''\
def benjamini_hochberg(p_values):
    """P-values adjusted by the method of Benjamini and Hochberg.

    Returns a dict with adjusted, in the order of the input.
    """''',
}
