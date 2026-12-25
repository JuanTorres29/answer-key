# Checks r/agrees.R with packages whose answer is known.
#
#   Rscript r/requirements.R
#   Rscript r/test_agrees.R

.libPaths(c(".rlib", .libPaths()))
suppressPackageStartupMessages(library(survival))
source("r/agrees.R")

# TRUE, or what `agrees` said
said <- function(f, method, convention = NULL) {
  tryCatch(agrees(f, method, convention, "keys/examples.json"), error = conditionMessage)
}
right <- function(f, method, convention = NULL) stopifnot(isTRUE(said(f, method, convention)))
follows <- function(f, method, words) {
  message <- said(f, method)
  if (!is.character(message) || !grepl(words, message, fixed = TRUE)) stop(method, ": ", message)
}

km <- function(time, event) {
  s <- summary(survfit(Surv(time, event) ~ 1))
  list(time = s$time, survival = s$surv, std_err = s$std.err)
}
right(km, "kaplan_meier")
follows(function(time, event) {
  s <- survfit(Surv(time, event) ~ 1)
  list(std_err = s$std.err[s$n.event > 0])
}, "kaplan_meier", "The error of the logarithm of the curve")

right(function(time, event, group) {
  s <- survdiff(Surv(time, event) ~ group)
  list(observed = s$obs[1], expected = s$exp[1], statistic = s$chisq, p_value = s$pvalue)
}, "logrank_test")

cox <- function(...) function(time, event, X) {
  s <- coxph(Surv(time, event) ~ X, ...)
  list(coef = coef(s), std_err = sqrt(diag(vcov(s))), lr_statistic = 2 * diff(s$loglik))
}
right(cox(), "cox_regression")
follows(cox(ties = "breslow"), "cox_regression", "Breslow's way with ties")
follows(cox(ties = "exact"), "cox_regression", "Cox's own way with ties")

icc <- function(...) function(ratings) list(single = irr::icc(ratings, ...)$value)
right(icc("twoway", "agreement"), "icc_agreement")
follows(icc("twoway", "consistency"), "icc_agreement", "Consistency, ICC(3,1)")
follows(icc(), "icc_agreement", "One way, ICC(1,1)")

pooled <- function(...) function(estimate, variance) {
  s <- metafor::rma(yi = estimate, vi = variance, ...)
  list(mean = c(s$beta), std_err = s$se, tau2 = s$tau2)
}
right(pooled(method = "DL"), "random_effects")
follows(pooled(), "random_effects", "Restricted maximum likelihood")
follows(pooled(method = "PM"), "random_effects", "Paule and Mandel")

right(function(tables) {
  s <- mantelhaen.test(aperm(tables, c(2, 3, 1)))
  list(odds_ratio = s$estimate, ci_low = s$conf.int[1], ci_high = s$conf.int[2])
}, "mantel_haenszel")

mack <- function(...) function(triangle) {
  s <- summary(suppressWarnings(ChainLadder::MackChainLadder(triangle, ...)))
  list(reserve = s$ByOrigin$IBNR, std_err = s$ByOrigin$Mack.S.E)
}
right(mack(est.sigma = "Mack"), "mack_chain_ladder")
follows(mack(), "mack_chain_ladder", "straight line through the logarithms")

# a convention that is written down is the one that the function has to follow
right(cox(ties = "breslow"), "cox_regression", "Breslow")
right(cox(ties = "exact"), "cox_regression", "Cox's own")
right(icc("twoway", "consistency"), "icc_agreement", "Consistency")
right(pooled(), "random_effects", "Restricted maximum likelihood")
right(mack(), "mack_chain_ladder", "straight line")
stopifnot(
  grepl("coef is -1.572125, and that way gives -1.509191",
        said(cox(), "cox_regression", "Breslow"), fixed = TRUE),
  grepl("in the name of none of these", said(cox(), "cox_regression", "Peto")),
  grepl("in the name of more than one", said(cox(), "cox_regression", "way with ties")),
  grepl("write it down: convention = \"Breslow's way with ties\"",
        said(cox(ties = "breslow"), "cox_regression"), fixed = TRUE)
)

# the same from a test of testthat, one that passes and one that has to fail
testthat::test_that("a Cox regression gives a known result", {
  testthat::expect_true(agrees(cox(), "cox_regression", keys = "keys/examples.json"))
})
stopifnot(inherits(
  try(testthat::test_that("and this one gives another", {
    testthat::expect_true(
      agrees(cox(ties = "breslow"), "cox_regression", keys = "keys/examples.json")
    )
  }), silent = TRUE), "try-error"
))

# a mistake is not taken for a convention, and a method without a key says so
wrong <- said(function(estimate, variance) list(mean = mean(estimate)), "random_effects")
stopifnot(grepl("mean is", wrong), !grepl("another convention", wrong))
stopifnot(grepl("There is no key", said(km, "anova")))
cat("agrees.R: everything as expected\n")
