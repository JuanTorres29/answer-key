# One function per method and package. Each one takes the arguments of a published example, calls the
# package with what it cannot do without, and gives back what it says. What comes in `...` goes to
# the package. `packages.R` and `options.R` use them.

suppressPackageStartupMessages({
  library(survival)
  library(survey)
})

km_survival <- function(a) {
  s <- summary(survfit(Surv(a$time, a$event) ~ 1))
  list(time = s$time, survival = s$surv, std_err = s$std.err)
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

cluster_sandwich <- function(a, ...) {
  fit <- lm(y ~ x, line(a))
  with_errors(fit, sandwich::vcovCL(fit, cluster = a$cluster, ...))
}

cluster_fixest <- function(a, ...) {
  fit <- fixest::feols(y ~ x, line(a), cluster = ~cluster, ...)
  with_errors(fit, vcov(fit))
}

cluster_estimatr <- function(a, ...) {
  fit <- estimatr::lm_robust(y ~ x, line(a), clusters = cluster, ...)
  list(coef = fit$coefficients, std_err = fit$std.error)
}

two_way_sandwich <- function(a, ...) {
  fit <- lm(y ~ x, line(a))
  with_errors(fit, sandwich::vcovCL(fit, cluster = data.frame(a$first, a$second), ...))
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
