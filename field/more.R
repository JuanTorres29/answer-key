# What more packages of R give on the same inputs: Rscript field/more.R inputs.json outputs.json
paths <- commandArgs(TRUE)
inputs <- jsonlite::fromJSON(paths[1], simplifyDataFrame = FALSE)
suppressPackageStartupMessages(library(survival))
line <- function(a) data.frame(y = a$y, x = a$X[, 2])
from <- function(s, est, se) list(coef = est, std_err = se)

calls <- list(
  list("prodlim", "kaplan_meier", function(a) {
    d <- as.data.frame(a); s <- prodlim::prodlim(prodlim::Hist(time, event) ~ 1, data = d)
    list(time = s$time, survival = s$surv, std_err = s$se.surv)
  }),
  list("mets", "kaplan_meier", function(a) {
    d <- as.data.frame(a); s <- mets::km(Surv(time, event) ~ 1, data = d)
    list(time = s$times, survival = s$surv)
  }),
  list("nphRCT", "logrank_test", function(a) {
    d <- as.data.frame(a); d$group <- factor(d$group)
    s <- nphRCT::wlrt(Surv(time, event) ~ group, data = d, method = "lr")
    list(statistic = s$z^2)
  }),
  list("nph", "logrank_test", function(a) {
    s <- nph::logrank.test(a$time, a$event, a$group); list(statistic = s$test$z^2, p_value = s$test$p)
  }),
  list("simtrial", "logrank_test", function(a) {
    d <- data.frame(tte = a$time, event = a$event, stratum = "All", treatment = ifelse(a$group == min(a$group), "control", "experimental"))
    s <- simtrial::wlr(simtrial::counting_process(d, arm = "experimental"), weight = simtrial::fh(0, 0)); list(statistic = s$z^2)
  }),
  list("survMisc", "logrank_test", function(a) {
    d <- as.data.frame(a); s <- survMisc::comp(survMisc::ten(Surv(time, event) ~ group, data = d))
    r <- attr(s, "lrt"); list(statistic = r$Z[1]^2)
  }),
  list("rms", "cox_regression", function(a) {
    d <- data.frame(time = a$time, event = a$event, a$X); s <- rms::cph(reformulate(names(d)[-(1:2)], "Surv(time, event)"), data = d)
    list(coef = coef(s), std_err = sqrt(diag(vcov(s))))
  }),
  list("eha", "cox_regression", function(a) {
    d <- data.frame(time = a$time, event = a$event, a$X); s <- eha::coxreg(reformulate(names(d)[-(1:2)], "Surv(time, event)"), data = d)
    list(coef = s$coefficients, std_err = sqrt(diag(as.matrix(s$var))))
  }),
  list("coxphf", "cox_regression", function(a) {
    d <- data.frame(time = a$time, event = a$event, a$X); s <- coxphf::coxphf(reformulate(names(d)[-(1:2)], "Surv(time, event)"), data = d, firth = FALSE)
    list(coef = s$coefficients, std_err = sqrt(diag(as.matrix(s$var))))
  }),
  list("mets", "cox_regression", function(a) {
    d <- data.frame(time = a$time, event = a$event, a$X); s <- mets::phreg(reformulate(names(d)[-(1:2)], "Surv(time, event)"), data = d)
    list(coef = coef(s), std_err = sqrt(diag(solve(-s$hessian))))
  }),
  list("timereg", "cox_regression", function(a) {
    d <- data.frame(time = a$time, event = a$event, a$X); n <- names(d)[-(1:2)]
    suppressPackageStartupMessages(library(timereg))
    s <- timereg::cox.aalen(as.formula(paste("Surv(time, event) ~", paste0("prop(", n, ")", collapse = "+"))), data = d, robust = 0, n.sim = 0)
    list(coef = s$gamma, std_err = sqrt(diag(as.matrix(s$var.gamma))))
  }),
  list("glmnet", "cox_regression", function(a) {
    X <- as.matrix(a$X); if (ncol(X) == 1) X <- cbind(X, 0)
    s <- glmnet::glmnet(X, Surv(a$time, a$event), family = "cox", lambda = 0, thresh = 1e-14, standardize = FALSE)
    list(coef = as.numeric(coef(s))[seq_len(ncol(as.matrix(a$X)))])
  }),
  list("psych", "icc_agreement", function(a) {
    s <- psych::ICC(a$ratings, lmer = FALSE)$results; list(single = s$ICC[2], average = s$ICC[5])
  }),
  list("DescTools", "icc_agreement", function(a) {
    s <- DescTools::ICC(a$ratings)$results; v <- as.numeric(as.character(s[, "est"])); list(single = v[2], average = v[5])
  }),
  list("rel", "icc_agreement", function(a) {
    g <- function(m) rel::icc(data = a$ratings, model = "two", type = "agreement", measure = m)$est
    list(single = g("single"), average = g("average"))
  }),
  list("SimplyAgree", "icc_agreement", function(a) {
    d <- as.data.frame(a$ratings); s <- SimplyAgree::reli_aov(data = d, wide = TRUE, col.names = names(d))$icc
    list(single = s$icc[s$type == "ICC2" | s$type == "ICC(A,1)"][1], average = s$icc[s$type == "ICC2k" | s$type == "ICC(A,k)"][1])
  }),
  list("meta", "random_effects", function(a) {
    s <- meta::metagen(TE = a$estimate, seTE = sqrt(a$variance), method.tau = "DL"); list(mean = s$TE.random, std_err = s$seTE.random, tau2 = s$tau2)
  }),
  list("rmeta", "random_effects", function(a) {
    s <- rmeta::meta.summaries(a$estimate, sqrt(a$variance), method = "random"); list(mean = s$summary, std_err = s$se.summary, tau2 = s$tau2)
  }),
  list("altmeta", "random_effects", function(a) {
    s <- altmeta::metahet(a$estimate, a$variance, n.resam = 10); list(mean = s$mu.RE, std_err = s$se.RE, tau2 = s$tau2.DL)
  }),
  list("mvmeta", "random_effects", function(a) {
    s <- mvmeta::mvmeta(a$estimate, S = a$variance, method = "mm"); list(mean = c(coef(s)), std_err = sqrt(c(vcov(s))), tau2 = c(s$Psi))
  }),
  list("mixmeta", "random_effects", function(a) {
    s <- mixmeta::mixmeta(a$estimate, S = a$variance, method = "mm"); list(mean = c(coef(s)), std_err = sqrt(c(vcov(s))), tau2 = c(s$Psi))
  }),
  list("gap", "random_effects", function(a) {
    k <- length(a$estimate); d <- data.frame(t(c(rbind(a$estimate, sqrt(a$variance))))); names(d) <- c(rbind(paste0("b", 1:k), paste0("se", 1:k)))
    s <- gap::metareg(d, k); list(mean = s$beta_r, std_err = s$se_r)
  }),
  list("epiR", "mantel_haenszel", function(a) {
    T <- a$tables; s <- epiR::epi.mh(T[, 1, 1], T[, 1, 1] + T[, 1, 2], T[, 2, 1], T[, 2, 1] + T[, 2, 2], names = paste(seq_len(dim(T)[1])), method = "odds.ratio")$OR.summary
    list(odds_ratio = s$est, ci_low = s$lower, ci_high = s$upper)
  }),
  list("rmeta", "mantel_haenszel", function(a) {
    T <- a$tables; s <- rmeta::meta.MH(T[, 1, 1] + T[, 1, 2], T[, 2, 1] + T[, 2, 2], T[, 1, 1], T[, 2, 1]); list(odds_ratio = exp(s$logMH), log_std_err = s$selogMH)
  }),
  list("meta", "mantel_haenszel", function(a) {
    T <- a$tables; s <- meta::metabin(T[, 1, 1], T[, 1, 1] + T[, 1, 2], T[, 2, 1], T[, 2, 1] + T[, 2, 2], sm = "OR", method = "MH")
    list(odds_ratio = exp(s$TE.common), log_std_err = s$seTE.common)
  }),
  list("Epi", "mantel_haenszel", function(a) {
    T <- a$tables; k <- dim(T)[1]
    named <- function(m) { dimnames(m) <- list(row = c("a", "b"), table = as.character(seq_len(k))); m }
    s <- Epi::mh(cases = named(t(T[, , 1])), denom = named(t(T[, , 2])), compare = "row", levels = c("b", "a"), cohort = FALSE); list(odds_ratio = c(s$ratio))
  }),
  list("epiDisplay", "mantel_haenszel", function(a) {
    m <- aperm(a$tables, c(2, 3, 1)); dimnames(m) <- list(r = 1:2, c = 1:2, s = seq_len(dim(m)[3]))
    s <- utils::capture.output(print(epiDisplay::mhor(mhtable = m, graph = FALSE))); v <- s[grep("M-H", s)][1]
    list(odds_ratio = as.numeric(regmatches(v, gregexpr("[0-9]+[.]?[0-9]*", v))[[1]])[1])
  }),
  list("FDRestimation", "benjamini_hochberg", function(a) list(adjusted = FDRestimation::p.fdr(pvalues = a$p, adjust.method = "BH")$`Results Matrix`[, "Adjusted p-values"])),
  list("sgof", "benjamini_hochberg", function(a) { s <- sgof::BH(a$p); list(adjusted = s$Adjusted.pvalues[rank(a$p, ties.method = "first")]) }),
  list("lfe", "ols_cluster", function(a) { d <- line(a); d$g <- factor(a$cluster); s <- summary(lfe::felm(y ~ x | 0 | 0 | g, d))$coefficients; from(s, s[, 1], s[, 2]) }),
  list("miceadds", "ols_cluster", function(a) {
    d <- line(a); d$g <- a$cluster; s <- miceadds::lm.cluster(data = d, formula = y ~ x, cluster = "g"); from(s, coef(s), sqrt(diag(vcov(s))))
  }),
  list("multiwayvcov", "ols_cluster", function(a) { s <- lm(y ~ x, line(a)); from(s, coef(s), sqrt(diag(multiwayvcov::cluster.vcov(s, a$cluster)))) }),
  list("rms", "ols_cluster", function(a) { d <- line(a); s <- rms::robcov(rms::ols(y ~ x, d, x = TRUE, y = TRUE), a$cluster); from(s, coef(s), sqrt(diag(vcov(s)))) }),
  list("plm", "ols_cluster", function(a) {
    d <- line(a); d$g <- a$cluster; s <- plm::plm(y ~ x, d, model = "pooling", index = "g"); from(s, coef(s), sqrt(diag(plm::vcovHC(s, type = "sss", cluster = "group"))))
  }),
  list("clubSandwich", "ols_cluster", function(a) { s <- lm(y ~ x, line(a)); from(s, coef(s), sqrt(diag(as.matrix(clubSandwich::vcovCR(s, a$cluster, type = "CR1S"))))) }),
  list("lfe", "ols_two_way_cluster", function(a) {
    d <- line(a); d$g <- factor(a$first); d$h <- factor(a$second); s <- summary(lfe::felm(y ~ x | 0 | 0 | g + h, d))$coefficients; from(s, s[, 1], s[, 2])
  }),
  list("multiwayvcov", "ols_two_way_cluster", function(a) { s <- lm(y ~ x, line(a)); from(s, coef(s), sqrt(diag(multiwayvcov::cluster.vcov(s, cbind(a$first, a$second))))) }),
  list("samplingbook", "stratified_mean", function(a) {
    s <- samplingbook::stratamean(y = a$y, h = a$stratum, Nh = as.numeric(unlist(a$stratum_size)[sort(unique(a$stratum))]))
    list(mean = s$mean, std_err = s$se)
  }),
  list("TeachingSampling", "stratified_mean", function(a) {
    h <- names(a$stratum_size); N <- unlist(a$stratum_size); n <- as.numeric(table(factor(a$stratum, h)))
    s <- TeachingSampling::E.STSI(N, n, factor(a$stratum, h), data.frame(y = a$y)); k <- dim(s)[2]
    list(mean = s[1, k, 2] / sum(N), std_err = s[2, k, 2] / sum(N))
  })
)

out <- lapply(calls, function(one) {
  name <- one[[1]]
  if (!requireNamespace(name, quietly = TRUE)) return(list(package = name, version = "missing", method = one[[2]], out = list()))
  got <- lapply(inputs[[one[[2]]]], function(a) tryCatch(
    { r <- NULL; utils::capture.output(r <- suppressWarnings(suppressMessages(one[[3]](a)))); lapply(r, function(v) I(unname(c(as.matrix(v))))) },
    error = function(e) list(failed = conditionMessage(e))
  ))
  list(package = name, version = as.character(packageVersion(name)), method = one[[2]], out = got)
})
writeLines(jsonlite::toJSON(out, auto_unbox = TRUE, digits = NA, na = "null"), paths[2])
