# What mets gives when several patients relapse in the same week, with the rows in one order and in another.
suppressPackageStartupMessages({library(survival); library(mets)})
cat("mets", as.character(packageVersion("mets")), "survival", as.character(packageVersion("survival")), "\n")
d <- data.frame(
  weeks = c(6, 6, 6, 6, 7, 9, 10, 10, 11, 13, 16, 17, 19, 20, 22, 23, 25, 32, 32, 34, 35,
            1, 1, 2, 2, 3, 4, 4, 5, 5, 8, 8, 8, 8, 11, 11, 12, 12, 15, 17, 22, 23),
  relapse = c(1, 1, 1, 0, 1, 0, 1, 0, 0, 1, 1, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, rep(1, 21)),
  drug = rep(1:0, each = 21))
b <- function(d) unname(coef(phreg(Surv(weeks, relapse) ~ drug, data = d)))
cat("phreg, the drug group first ", format(b(d), digits = 7), "\n")
cat("phreg, the same rows upside down", format(b(d[42:1, ]), digits = 7), "\n")
set.seed(1); s <- replicate(200, b(d[sample(42), ])); cat("phreg, 200 random orders: from", format(min(s)), "to", format(max(s)), "different:", length(unique(round(s, 5))), "\n")
for (t in c("breslow", "efron", "exact")) cat("coxph", t, format(unname(coef(coxph(Surv(weeks, relapse) ~ drug, data = d, ties = t))), digits = 7), format(unname(coef(coxph(Surv(weeks, relapse) ~ drug, data = d[42:1, ], ties = t))), digits = 7), "\n")
print(summary(phreg(Surv(weeks, relapse) ~ drug, data = d)))
k <- km(Surv(weeks, relapse) ~ 1, data = d[d$drug == 1, ]); print(data.frame(time = k$times, surv = k$surv))
print(summary(survfit(Surv(weeks, relapse) ~ 1, data = d[d$drug == 1, ]))$surv)
# No effect at all: 300 people per arm, times in whole months, rows sorted by arm as they usually come
one <- function(i) {
  n <- 300; T <- ceiling(rexp(2 * n, 0.1)); d <- data.frame(t = pmin(T, 24), e = as.integer(T <= 24), arm = rep(0:1, each = n))
  g <- function(d) { f <- phreg(Surv(t, e) ~ arm, data = d); c(coef(f), summary(f)$coef[1, 4]) }
  c(g(d), g(d[(2 * n):1, ]), summary(coxph(Surv(t, e) ~ arm, data = d))$coef[1, c(1, 5)])
}
r <- t(sapply(1:500, one)); cat("mean coefficient", round(colMeans(r[, c(1, 3, 5)]), 4), "p < 0.05 in", round(100 * colMeans(r[, c(2, 4, 6)] < 0.05), 1), "% (sorted by arm, upside down, coxph)\n")
# A trial that comes with R, in months
v <- transform(veteran, months = ceiling(time / 30.44), trt = as.integer(trt == 2)); v <- v[order(v$trt), ]
f <- function(d) round(coef(phreg(Surv(months, status) ~ trt + karno, data = d)), 4)
print(rbind(sorted = f(v), upside_down = f(v[nrow(v):1, ]), efron = round(coef(coxph(Surv(months, status) ~ trt + karno, data = v)), 4), breslow = round(coef(coxph(Surv(months, status) ~ trt + karno, data = v, ties = "breslow")), 4)))
