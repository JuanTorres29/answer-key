# Calls packages of R as their users would: Rscript calls.R inputs.json outputs.jsonl
#
# Rscript calls.R --list    prints the packages
suppressPackageStartupMessages(library(survival))

line <- function(a, ...) data.frame(y = a$y, x = a$X[, 2], ...)
follow <- function(a, ...) data.frame(time = a$time, event = a$event, ...)
on <- function(d) reformulate(setdiff(names(d), c("time", "event")), "Surv(time, event)")
fitted <- function(coef, variance) list(coef = coef, std_err = sqrt(diag(as.matrix(variance))))
pooled <- function(mean, std_err, tau2 = NULL) list(mean = mean, std_err = std_err, tau2 = tau2)
sizes <- function(tables) list(tables[, 1, 1], tables[, 1, 1] + tables[, 1, 2], tables[, 2, 1], tables[, 2, 1] + tables[, 2, 2])

calls <- list(
  # ----- survival
  list("prodlim", "kaplan_meier", function(a) {
    s <- prodlim::prodlim(prodlim::Hist(time, event) ~ 1, data = follow(a))
    list(time = s$time, survival = s$surv, std_err = s$se.surv)
  }),
  list("mets", "kaplan_meier", function(a) {
    s <- mets::km(Surv(time, event) ~ 1, data = follow(a)); list(time = s$times, survival = s$surv)
  }),
  list("nphRCT", "logrank_test", function(a) {
    s <- nphRCT::wlrt(Surv(time, event) ~ group, data = follow(a, group = factor(a$group)), method = "lr")
    list(statistic = s$z^2)
  }),
  list("nph", "logrank_test", function(a) {
    s <- nph::logrank.test(a$time, a$event, a$group)
    list(statistic = s$test$z^2, p_value = s$test$p)
  }),
  list("simtrial", "logrank_test", function(a) {
    arm <- ifelse(a$group == min(a$group), "control", "experimental")
    d <- data.frame(tte = a$time, event = a$event, stratum = "All", treatment = arm)
    s <- simtrial::wlr(simtrial::counting_process(d, arm = "experimental"), weight = simtrial::fh(0, 0))
    list(statistic = s$z^2)
  }),
  list("rms", "cox_regression", function(a) {
    d <- follow(a, a$X); s <- rms::cph(on(d), data = d); fitted(coef(s), vcov(s))
  }),
  list("eha", "cox_regression", function(a) {
    d <- follow(a, a$X); s <- eha::coxreg(on(d), data = d); fitted(s$coefficients, s$var)
  }),
  list("coxphf", "cox_regression", function(a) {
    d <- follow(a, a$X); s <- coxphf::coxphf(on(d), data = d, firth = FALSE); fitted(s$coefficients, s$var)
  }),
  list("mets", "cox_regression", function(a) {
    d <- follow(a, a$X); s <- mets::phreg(on(d), data = d); fitted(coef(s), solve(-s$hessian))
  }),
  list("timereg", "cox_regression", function(a) {
    suppressPackageStartupMessages(library(timereg))               # its formulas need prop()
    d <- follow(a, a$X); x <- paste0("prop(", names(d)[-(1:2)], ")", collapse = " + ")
    s <- cox.aalen(as.formula(paste("Surv(time, event) ~", x)), data = d, robust = 0, n.sim = 0)
    fitted(s$gamma, s$var.gamma)
  }),
  list("glmnet", "cox_regression", function(a) {
    X <- as.matrix(a$X); more <- if (ncol(X) == 1) cbind(X, 0) else X       # it asks for two columns
    s <- glmnet::glmnet(more, Surv(a$time, a$event), family = "cox", lambda = 0, thresh = 1e-14, standardize = FALSE)
    list(coef = as.numeric(coef(s))[seq_len(ncol(X))])
  }),
  # ----- agreement
  list("psych", "icc_agreement", function(a) {
    s <- psych::ICC(a$ratings, lmer = FALSE)$results$ICC
    list(one_way = s[1], single = s[2], consistency = s[3], average = s[5])
  }),
  list("DescTools", "icc_agreement", function(a) {
    s <- as.numeric(as.character(DescTools::ICC(a$ratings)$results[, "est"]))
    list(one_way = s[1], single = s[2], consistency = s[3], average = s[5])
  }),
  list("SimplyAgree", "icc_agreement", function(a) {
    d <- as.data.frame(a$ratings); s <- SimplyAgree::reli_aov(data = d, wide = TRUE, col.names = names(d))$icc
    list(single = s$icc[s$type %in% c("ICC2", "ICC(A,1)")][1], average = s$icc[s$type %in% c("ICC2k", "ICC(A,k)")][1])
  }),
  # ----- pooled studies
  list("meta", "random_effects", function(a) {
    s <- meta::metagen(TE = a$estimate, seTE = sqrt(a$variance), method.tau = "DL")
    pooled(s$TE.random, s$seTE.random, s$tau2)
  }),
  list("rmeta", "random_effects", function(a) {
    s <- rmeta::meta.summaries(a$estimate, sqrt(a$variance), method = "random")
    pooled(s$summary, s$se.summary, s$tau2)
  }),
  list("mvmeta", "random_effects", function(a) {
    s <- mvmeta::mvmeta(a$estimate, S = a$variance, method = "mm"); pooled(coef(s), sqrt(vcov(s)), s$Psi)
  }),
  list("mixmeta", "random_effects", function(a) {
    s <- mixmeta::mixmeta(a$estimate, S = a$variance, method = "mm"); pooled(coef(s), sqrt(vcov(s)), s$Psi)
  }),
  list("gap", "random_effects", function(a) {
    k <- length(a$estimate); d <- data.frame(t(c(rbind(a$estimate, sqrt(a$variance)))))
    names(d) <- c(rbind(paste0("b", 1:k), paste0("se", 1:k))); s <- gap::metareg(d, k)
    pooled(s$beta_r, s$se_r)
  }),
  list("rmeta", "mantel_haenszel", function(a) {
    n <- sizes(a$tables); s <- rmeta::meta.MH(n[[2]], n[[4]], n[[1]], n[[3]])
    list(odds_ratio = exp(s$logMH), log_std_err = s$selogMH)
  }),
  list("meta", "mantel_haenszel", function(a) {
    n <- sizes(a$tables); s <- meta::metabin(n[[1]], n[[2]], n[[3]], n[[4]], sm = "OR", method = "MH")
    list(odds_ratio = exp(s$TE.common), log_std_err = s$seTE.common)
  }),
  list("Epi", "mantel_haenszel", function(a) {
    each <- as.character(seq_len(dim(a$tables)[1]))
    named <- function(m) { dimnames(m) <- list(row = c("a", "b"), table = each); m }
    s <- Epi::mh(cases = named(t(a$tables[, , 1])), denom = named(t(a$tables[, , 2])), compare = "row", levels = c("b", "a"), cohort = FALSE)
    list(odds_ratio = s$ratio)
  }),
  list("epiDisplay", "mantel_haenszel", function(a) {
    m <- aperm(a$tables, c(2, 3, 1)); dimnames(m) <- list(r = 1:2, c = 1:2, s = seq_len(dim(m)[3]))
    s <- utils::capture.output(print(epiDisplay::mhor(mhtable = m, graph = FALSE))); s <- s[grep("M-H", s)][1]
    list(odds_ratio = as.numeric(regmatches(s, gregexpr("[0-9]+[.]?[0-9]*", s))[[1]])[1])
  }),
  # ----- many comparisons
  list("FDRestimation", "benjamini_hochberg", function(a) {
    s <- FDRestimation::p.fdr(pvalues = a$p_values, adjust.method = "BH")
    list(adjusted = s$`Results Matrix`[, "Adjusted p-values"])
  }),
  list("sgof", "benjamini_hochberg", function(a) {
    list(adjusted = sgof::BH(a$p_values)$Adjusted.pvalues[rank(a$p_values, ties.method = "first")])
  }),
  # ----- regression
  list("lfe", "ols_cluster", function(a) {
    s <- summary(lfe::felm(y ~ x | 0 | 0 | g, line(a, g = factor(a$cluster))))$coefficients
    list(coef = s[, 1], std_err = s[, 2])
  }),
  list("miceadds", "ols_cluster", function(a) {
    s <- miceadds::lm.cluster(data = line(a, g = a$cluster), formula = y ~ x, cluster = "g"); fitted(coef(s), vcov(s))
  }),
  list("multiwayvcov", "ols_cluster", function(a) {
    s <- lm(y ~ x, line(a)); fitted(coef(s), multiwayvcov::cluster.vcov(s, a$cluster))
  }),
  list("rms", "ols_cluster", function(a) {
    s <- rms::robcov(rms::ols(y ~ x, line(a), x = TRUE, y = TRUE), a$cluster); fitted(coef(s), vcov(s))
  }),
  list("plm", "ols_cluster", function(a) {
    s <- plm::plm(y ~ x, line(a, g = a$cluster), model = "pooling", index = "g")
    fitted(coef(s), plm::vcovHC(s, type = "sss", cluster = "group"))
  }),
  list("clubSandwich", "ols_cluster", function(a) {
    s <- lm(y ~ x, line(a)); fitted(coef(s), clubSandwich::vcovCR(s, a$cluster, type = "CR1S"))
  }),
  list("lfe", "ols_two_way_cluster", function(a) {
    s <- summary(lfe::felm(y ~ x | 0 | 0 | g + h, line(a, g = factor(a$first), h = factor(a$second))))$coefficients
    list(coef = s[, 1], std_err = s[, 2])
  }),
  list("multiwayvcov", "ols_two_way_cluster", function(a) {
    s <- lm(y ~ x, line(a)); fitted(coef(s), multiwayvcov::cluster.vcov(s, cbind(a$first, a$second)))
  }),
  # ----- surveys
  list("samplingbook", "stratified_mean", function(a) {
    s <- samplingbook::stratamean(y = a$y, h = a$stratum, Nh = as.numeric(unlist(a$stratum_size)[sort(unique(a$stratum))]))
    list(mean = s$mean, std_err = s$se)
  })
)

paths <- commandArgs(TRUE)
if (paths[1] == "--list") {
  writeLines(unique(vapply(calls, `[[`, "", 1)))
  quit()
}
inputs <- jsonlite::fromJSON(paths[1], simplifyDataFrame = FALSE)
numbers <- function(got) lapply(Filter(Negate(is.null), got), function(v) I(as.numeric(unlist(v))))
rows <- vapply(calls, function(one) {
  got <- lapply(inputs[[one[[2]]]], function(a) tryCatch(
    { r <- NULL; utils::capture.output(r <- suppressWarnings(suppressMessages(one[[3]](a)))); numbers(r) },
    error = function(e) list(failed = conditionMessage(e))
  ))
  version <- tryCatch(as.character(packageVersion(one[[1]])), error = function(e) "missing")
  row <- list(language = "R", package = one[[1]], method = one[[2]], version = version, out = got)
  as.character(jsonlite::toJSON(row, auto_unbox = TRUE, digits = NA, na = "null"))
}, "")
writeLines(rows, paths[2])
