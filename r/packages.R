# What well-known R packages give on the published examples, with their default options.
#
#   Rscript r/requirements.R
#   python -m bank.export
#   Rscript r/packages.R
#
# As in bank/packages.py, a number that differs is not an error of the package: it follows
# another convention for the same method. For each one that differs there is also the option
# that brings back the published number, and it is checked.

.libPaths(c(".rlib", .libPaths()))
suppressPackageStartupMessages({
  library(survival)
  library(survey)
})
examples <- jsonlite::fromJSON(".cache/examples.json", simplifyDataFrame = FALSE)


# ----- each function calls one package with what it cannot do without; `...` is for later

km_survival <- function(a) {
  s <- summary(survfit(Surv(a$time, a$event) ~ 1))
  list(time = s$time, survival = s$surv, std_err = s$std.err)
}

km_field <- function(a) {
  s <- survfit(Surv(a$time, a$event) ~ 1)
  list(std_err = s$std.err[s$n.event > 0])
}

logrank_survival <- function(a) {
  s <- survdiff(Surv(a$time, a$event) ~ a$group)
  list(observed = s$obs[1], expected = s$exp[1], statistic = s$chisq, p_value = s$pvalue)
}

cox_survival <- function(a, ...) {
  s <- coxph(Surv(a$time, a$event) ~ a$X, ...)
  list(coef = coef(s), std_err = sqrt(diag(vcov(s))), lr_statistic = 2 * diff(s$loglik))
}

icc_irr <- function(a, ...) {
  one <- irr::icc(a$ratings, ..., unit = "single")
  all <- irr::icc(a$ratings, ..., unit = "average")
  list(single = one$value, average = all$value)
}

meta_metafor <- function(a, ...) {
  s <- metafor::rma(yi = a$estimate, vi = a$variance, ...)
  list(mean = c(s$beta), std_err = s$se, tau2 = s$tau2, q = s$QE, i2 = s$I2)
}

mh_stats <- function(a) {
  s <- mantelhaen.test(aperm(a$tables, c(2, 3, 1)))
  list(odds_ratio = s$estimate, ci_low = s$conf.int[1], ci_high = s$conf.int[2])
}

mean_and_error <- function(s) list(mean = coef(s), std_err = SE(s))

stratified_survey <- function(a) {
  d <- data.frame(y = a$y, h = a$stratum, N = unlist(a$stratum_size)[a$stratum])
  mean_and_error(svymean(~y, svydesign(id = ~1, strata = ~h, fpc = ~N, data = d)))
}

districts <- function(a) {
  d <- data.frame(y = a$y, g = a$cluster, N = a$clusters_in_population)
  if (!is.null(a$group)) d$h <- a$group
  svydesign(id = ~g, fpc = ~N, data = d)
}

cluster_survey <- function(a) mean_and_error(svymean(~y, districts(a)))

post_survey <- function(a) {
  size <- data.frame(h = names(a$group_size), Freq = unlist(a$group_size))
  mean_and_error(svymean(~y, postStratify(districts(a), ~h, size)))
}

line <- function(a) {
  d <- data.frame(y = a$y, x = a$X[, 2])
  for (g in intersect(c("cluster", "first", "second"), names(a))) d[[g]] <- a[[g]]
  d
}

with_errors <- function(fit, variance) list(coef = coef(fit), std_err = sqrt(diag(variance)))

cluster_sandwich <- function(a) {
  fit <- lm(y ~ x, line(a))
  with_errors(fit, sandwich::vcovCL(fit, cluster = a$cluster))
}

cluster_fixest <- function(a) {
  fit <- fixest::feols(y ~ x, line(a), cluster = ~cluster)
  with_errors(fit, vcov(fit))
}

cluster_estimatr <- function(a, ...) {
  fit <- estimatr::lm_robust(y ~ x, line(a), clusters = cluster, ...)
  list(coef = fit$coefficients, std_err = fit$std.error)
}

two_way_sandwich <- function(a) {
  fit <- lm(y ~ x, line(a))
  with_errors(fit, sandwich::vcovCL(fit, cluster = data.frame(a$first, a$second)))
}

two_way_fixest <- function(a, ...) {
  fit <- fixest::feols(y ~ x, line(a), cluster = ~ first + second, ...)
  with_errors(fit, vcov(fit))
}

newey_sandwich <- function(a, ...) {
  fit <- lm(y ~ x, line(a))
  with_errors(fit, sandwich::NeweyWest(fit, lag = a$lags, ...))
}

mack_chainladder <- function(a, ...) {
  s <- summary(suppressWarnings(ChainLadder::MackChainLadder(a$triangle, ...)))
  list(reserve = s$ByOrigin$IBNR, std_err = s$ByOrigin$Mack.S.E)
}

one_year_chainladder <- function(a, ...) {
  s <- ChainLadder::CDR(suppressWarnings(ChainLadder::MackChainLadder(a$triangle, ...)))
  years <- seq_len(nrow(s) - 1)
  list(
    reserve = s$IBNR[years], std_err = s[["CDR(1)S.E."]][years],
    total_std_err = s[["CDR(1)S.E."]][nrow(s)]
  )
}

credibility_actuar <- function(a, ...) {
  n <- ncol(a$ratio)
  d <- data.frame(group = seq_len(nrow(a$ratio)), a$ratio, a$weight)
  names(d)[-1] <- c(paste0("r", 1:n), paste0("w", 1:n))
  s <- do.call(actuar::cm, list(
    ~group, d, ratios = as.name("r1"), weights = as.name("w1"), ...
  )[0:2] |> c(list(ratios = quote(r1:r12), weights = quote(w1:w12)), list(...)))
  list(collective = s$means[[1]], between = s$unbiased[1], within = s$unbiased[2])
}

bh_stats <- function(a) {
  list("hypotheses with `adjusted` <= 0.05" = sum(p.adjust(a$p_values, "BH") <= 0.05))
}


# ----- method, package, call, which published example, why it differs, option that brings it back

calls <- list(
  list("kaplan_meier", "survival", km_survival),
  list("logrank_test", "survival", logrank_survival),
  list("cox_regression", "survival", cox_survival),
  list(
    "icc_agreement", "irr", icc_irr,
    why = "one way, ICC(1,1), and not two ways with absolute agreement",
    option = list(model = "twoway", type = "agreement")
  ),
  list(
    "random_effects", "metafor", meta_metafor,
    why = "variance between studies by restricted maximum likelihood, not by DerSimonian and Laird",
    option = list(method = "DL")
  ),
  list("mantel_haenszel", "stats", mh_stats),
  list("stratified_mean", "survey", stratified_survey),
  list("cluster_mean", "survey", cluster_survey),
  list("poststratified_mean", "survey", post_survey),
  list("ols_cluster", "sandwich", cluster_sandwich, example = 2),
  list("ols_cluster", "fixest", cluster_fixest, example = 2),
  list(
    "ols_cluster", "estimatr", cluster_estimatr, example = 2,
    why = "a correction for few groups by the leverage of each one (CR2), not by one factor",
    option = list(se_type = "stata")
  ),
  list("ols_two_way_cluster", "sandwich", two_way_sandwich),
  list(
    "ols_two_way_cluster", "fixest", two_way_fixest,
    why = "one small-sample factor for the three parts, that of the grouping with fewer groups",
    option = list(ssc = fixest::ssc(G.df = "conventional"))
  ),
  list(
    "newey_west", "sandwich", newey_sandwich,
    why = "the series is whitened first, and no small-sample factor",
    option = list(prewhite = FALSE, adjust = TRUE)
  ),
  list(
    "mack_chain_ladder", "ChainLadder", mack_chainladder, example = 2,
    why = "last variance parameter extrapolated by log-linear regression, not by Mack's rule",
    option = list(est.sigma = "Mack")
  ),
  list(
    "one_year_reserve_risk", "ChainLadder", one_year_chainladder,
    why = "last variance parameter extrapolated by log-linear regression, not by Mack's rule",
    option = list(est.sigma = "Mack")
  ),
  list("buhlmann_straub", "actuar", credibility_actuar),
  list("benjamini_hochberg", "stats", bh_stats)
)


# The first output that is not what was printed, with the same rule as bank/check.py.
differs <- function(got, published) {
  names(published) <- sub("^`(\\w+)`$", "\\1", names(published))
  compared <- intersect(names(published), names(got))
  stopifnot(length(compared) > 0)
  for (name in compared) {
    text <- published[[name]]
    decimals <- ifelse(grepl(".", text, fixed = TRUE), nchar(sub(".*\\.", "", text)), 0)
    values <- as.numeric(unlist(got[[name]]))
    stopifnot(length(values) == length(text))
    off <- which(!(abs(values - as.numeric(text)) <= 0.55 * 10^-decimals))
    if (length(off)) {
      return(list(output = name, gives = signif(values[off[1]], 7), published = text[off[1]]))
    }
  }
  NULL
}

as_text <- function(option) {
  if (is.null(option)) return("")
  if ("ssc" %in% names(option)) return("ssc = ssc(G.df = \"conventional\")")
  paste(names(option), vapply(option, deparse, ""), sep = " = ", collapse = ", ")
}

rows <- lapply(calls, function(one) {
  example <- examples[[one[[1]]]][[if (is.null(one$example)) 1 else one$example]]
  off <- differs(one[[3]](example$arguments), example$published)
  if (!is.null(off)) {
    back <- do.call(one[[3]], c(list(example$arguments), one$option))
    still <- differs(back, example$published)
    if (!is.null(still)) stop(one[[1]], " ", one[[2]], ": the option does not bring it back")
  }
  data.frame(
    method = one[[1]], package = one[[2]], version = as.character(packageVersion(one[[2]])),
    agrees = as.integer(is.null(off)), output = if (is.null(off)) "" else off$output,
    default_gives = if (is.null(off)) "" else as.character(off$gives),
    published = if (is.null(off)) "" else off$published,
    why = if (is.null(off)) "" else one$why, option = if (is.null(off)) "" else as_text(one$option)
  )
})
report <- do.call(rbind, rows)
field <- function(x) ifelse(grepl("[\",]", x), paste0("\"", gsub("\"", "\"\"", x), "\""), x)
lines <- do.call(paste, c(lapply(report, field), sep = ","))
file <- file("results/packages_r.csv", "wb")
writeLines(c(paste(names(report), collapse = ","), lines), file)
close(file)
print(report[c("method", "package", "agrees", "output", "default_gives", "published")])
