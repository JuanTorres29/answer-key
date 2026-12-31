# What Stata 18 gave, against what the key says to write in R. The data and the numbers of Stata come
# from the tests of StatsPAI: see stata18/README.md.
#
#   Rscript r/requirements.R
#   Rscript r/stata18.R

if (dir.exists(".rlib")) .libPaths(c(".rlib", .libPaths()))
suppressMessages(library(fixest))
library(sandwich)
library(estimatr)

gave <- read.csv("stata18/gave.csv")
regress_two <- read.csv("stata18/regress_two.csv")
reghdfe_two <- read.csv("stata18/reghdfe_two.csv")
other <- read.csv("stata18/other.csv")
other <- other[order(other$t), ]
panel <- read.csv("stata18/panel.csv")
absorb <- read.csv("stata18/absorb.csv")
one_row <- read.csv("stata18/one_row.csv")
page <- paste(readLines("keys/stata_in_r.md"), collapse = " ")

# The errors of the call, each one divided by that of Stata.
beside <- function(got, command) {
  stata <- gave[gave$command == command, ]
  if (!nrow(stata)) stop("Stata did not run ", command)
  names(got) <- sub("^\\(Intercept\\)$", "_cons", sub("^fit_", "", names(got)))
  got[stata$coefficient] / stata$std_err
}

same <- function(what, got, command) {
  off <- max(abs(beside(got, command) - 1))
  if (is.na(off) || off > 1e-9) stop(what, " is off by ", signif(off, 2), " from ", command)
  cat(sprintf("%-58s as %s\n", what, command))
}

# The usual call, where it does not give the errors of Stata: how far the farthest one is, and
# that keys/stata_in_r.md says so.
apart <- function(what, got, command) {
  ratio <- beside(got, command)
  far <- ratio[which.max(abs(ratio - 1))]
  said <- paste0(signif(100 * abs(far - 1), 2), "% ", if (far > 1) "larger" else "smaller")
  if (is.na(far) || !grepl(said, page, fixed = TRUE)) stop(what, ": ", said, ", ", command)
  cat(sprintf("%-58s %s than %s\n", what, said, command))
}

# The factor that the page gives for the usual call, worked out from N, K, F and G.
times <- function(factor, got, command, N, K = 3, F = NA, G = NA, near = 1e-9) {
  known <- Filter(Negate(is.na), list(N = N, K = K, F = F, G = G))
  known <- paste(names(known), "=", format(unlist(known), big.mark = ",", trim = TRUE))
  known <- paste(paste(head(known, -1), collapse = ", "), "and", tail(known, 1))
  start <- regexpr(paste0("`", factor, "` times: "), page, fixed = TRUE)
  if (start < 0) stop("not in the page: ", factor)
  row <- trimws(sub("[|].*", "", substring(page, start)))
  if (!endsWith(row, paste("with", known))) stop("the page has other values for ", factor, ": ", known)
  by_hand <- eval(parse(text = factor), list(N = N, K = K, F = F, G = G))
  off <- max(abs(beside(got, command) / by_hand - 1))
  if (is.na(off) || off > near) stop(factor, " is off by ", signif(off, 2), " in ", command)
  cat(sprintf("%-58s %.4f times %s\n", factor, by_hand, command))
}

# When an eigenvalue of the variance comes out below zero, Stata sets it to zero. fixest does it too,
# and says so in a message. In sandwich you have to ask for it, with fix = TRUE.
errors <- function(...) suppressWarnings(suppressMessages(se(feols(...))))
own <- ssc(G.df = "conventional")
none <- ssc(K.adj = FALSE, G.adj = FALSE)
fit <- lm(y ~ x1 + x2, regress_two)
weighted <- lm(y ~ x1 + x2, regress_two, weights = w)
both <- regress_two[c("a", "b")]
long <- lm(y ~ d + x1 + x2 + x3, other)

# What Stata calls robust is HC1, and after xtreg it is one group for each panel.
command <- "regress y x1 x2, vce(robust)"
pooled <- lm(y ~ x1 + x2, panel)
same("fixest, vcov = \"hetero\"", errors(y ~ x1 + x2, panel, vcov = "hetero"), command)
same("sandwich, vcovHC(type = \"HC1\")", sqrt(diag(vcovHC(pooled, type = "HC1"))), command)
same("estimatr, lm_robust(se_type = \"stata\")",
     lm_robust(y ~ x1 + x2, panel, se_type = "stata")$std.error, command)
apart("sandwich, vcovHC() as it is", sqrt(diag(vcovHC(pooled))), command)
command <- "xtreg y x1 x2, fe vce(robust)"
same("fixest, cluster = ~id", errors(y ~ x1 + x2 | id, panel, cluster = ~id), command)
apart("fixest, vcov = \"hetero\"", errors(y ~ x1 + x2 | id, panel, vcov = "hetero"), command)

command <- "regress y d x1 x2 x3, vce(cluster g)"
same("fixest", errors(y ~ d + x1 + x2 + x3, other, cluster = ~g), command)
same("sandwich", sqrt(diag(vcovCL(long, cluster = other$g))), command)
same("estimatr, lm_robust(se_type = \"stata\")",
     lm_robust(y ~ d + x1 + x2 + x3, other, clusters = g, se_type = "stata")$std.error, command)

# Fixed effects that lie inside the groups: fixest leaves them out of K, and lm counts them when each
# one is a dummy. After a logit, sandwich multiplies by G / (G - 1) and nothing more.
counties <- read.csv("stata18/counties.csv")
same("fixest, with the effects after the bar",
     errors(lemp ~ d | countyreal + year, counties, cluster = ~countyreal),
     "xtdidregress (lemp) (d), group(countyreal) time(year)")
dummies <- lm(lemp ~ d + factor(year) + factor(countyreal), counties)
same("sandwich, with one dummy for each effect",
     sqrt(diag(vcovCL(dummies, cluster = counties$countyreal))),
     "didregress (lemp) (d), group(countyreal) time(year)")
states <- read.csv("stata18/states.csv")
for (command in c("xtreg l_homicide post unemployrt i.year, fe vce(cluster sid)",
                  "reghdfe l_homicide post unemployrt i.year, absorb(sid) vce(cluster sid)")) {
  same("fixest, with the effects after the bar",
       errors(l_homicide ~ post + unemployrt | sid + year, states, cluster = ~sid), command)
}
command <- "xtreg y x1 x2, fe vce(cluster st)"
same("fixest, with the effects after the bar",
     errors(y ~ x1 + x2 | id, panel, cluster = ~st), command)
dummies <- lm(y ~ x1 + x2 + factor(id), panel)
counted <- sqrt(diag(vcovCL(dummies, cluster = panel$st)))
apart("sandwich, with one dummy for each effect", counted, command)
times("sqrt((N - K) / (N - K - F + 1))", counted, command, N = nrow(panel), F = length(unique(panel$id)))
apart("estimatr, lm_robust(se_type = \"stata\")",
      lm_robust(y ~ x1 + x2, panel, fixed_effects = ~id, clusters = st, se_type = "stata")$std.error,
      command)

# Some effects have a single row. fixest and reghdfe leave those rows out, and xtreg and areg count
# them.
command <- "xtreg y x z, fe vce(cluster id)"
same("fixest, fixef.rm = \"none\"",
     errors(y ~ x + z | id, one_row, cluster = ~id, fixef.rm = "none"), command)
apart("fixest, as it is", errors(y ~ x + z | id, one_row, cluster = ~id), command)
command <- "reghdfe y x1 x2, absorb(firm year) vce(cluster firm)"
same("fixest, as it is", errors(y ~ x1 + x2 | firm + year, absorb, cluster = ~firm), command)
command <- "areg y x1 x2, absorb(firm) vce(cluster firm)"
same("fixest, ssc(K.fixef = \"full\"), fixef.rm = \"none\"",
     errors(y ~ x1 + x2 | firm, absorb, cluster = ~firm, ssc = ssc(K.fixef = "full"),
            fixef.rm = "none"), command)
dummies <- lm(y ~ x1 + x2 + factor(firm), absorb)
same("sandwich, with one dummy for each effect",
     sqrt(diag(vcovCL(dummies, cluster = absorb$firm))), command)
same("estimatr, lm_robust(se_type = \"stata\")",
     lm_robust(y ~ x1 + x2, absorb, fixed_effects = ~firm, clusters = firm, se_type = "stata")$std.error,
     command)
apart("fixest, with the effects after the bar",
      errors(y ~ x1 + x2 | firm, absorb, cluster = ~firm), command)
times("sqrt((N - K - F + 1) / (N - K))",
      errors(y ~ x1 + x2 | firm, absorb, cluster = ~firm, fixef.rm = "none"), command,
      N = nrow(absorb), F = length(unique(absorb$firm)))
binary <- read.csv("stata18/logit.csv")
yes <- glm(bb ~ x1 + sec0, binomial, binary, control = list(epsilon = 1e-14))
same("sandwich, after glm", sqrt(diag(vcovCL(yes, cluster = binary$cl))),
     "logit bb x1 sec0, vce(cluster cl)")
command <- "logit bb x1 sec0, vce(cluster cl)"
other_way <- se(feglm(bb ~ x1 + sec0, binary, binomial, cluster = ~cl, glm.tol = 1e-12))
apart("fixest, feglm(family = binomial)", other_way, command)
# feglm stops one step before glm does, so here the match is to six digits.
times("sqrt((N - 1) / (N - K))", other_way, command, N = nrow(binary), near = 1e-6)

# With instruments, Stata multiplies by nothing unless it is told `small`, and fixest does.
two_stages <- function(...) errors(y ~ x1 + x2 + x3 | d ~ z1 + z2, other, ...)
robust_iv <- function(...) {
  iv_robust(y ~ d + x1 + x2 + x3 | z1 + z2 + x1 + x2 + x3, other, ...)$std.error
}
command <- "ivregress 2sls y x1 x2 x3 (d = z1 z2), vce(robust)"
same("fixest, vcov = \"hetero\", ssc = ssc(K.adj = FALSE)",
     two_stages(vcov = "hetero", ssc = ssc(K.adj = FALSE)), command)
same("estimatr, iv_robust(se_type = \"HC0\")", robust_iv(se_type = "HC0"), command)
apart("fixest, vcov = \"hetero\"", two_stages(vcov = "hetero"), command)
times("sqrt(N / (N - K))", two_stages(vcov = "hetero"), command, N = nrow(other), K = 5)
same("fixest, vcov = \"hetero\"", two_stages(vcov = "hetero"), paste(command, "small"))
same("estimatr, iv_robust(se_type = \"stata\")", robust_iv(se_type = "stata"), paste(command, "small"))
command <- "ivregress 2sls y x1 x2 x3 (d = z1 z2), vce(cluster g)"
same("fixest, ssc = ssc(K.adj = FALSE, G.adj = FALSE)", two_stages(cluster = ~g, ssc = none), command)
same("estimatr, iv_robust(se_type = \"CR0\")", robust_iv(clusters = g, se_type = "CR0"), command)
apart("fixest, as it is", two_stages(cluster = ~g), command)
times("sqrt(G / (G - 1) * (N - 1) / (N - K))", two_stages(cluster = ~g), command,
      N = nrow(other), K = 5, G = length(unique(other$g)))
same("fixest, as it is", two_stages(cluster = ~g), paste(command, "small"))
same("estimatr, iv_robust(se_type = \"stata\")", robust_iv(clusters = g, se_type = "stata"),
     paste(command, "small"))

# For the p-values, fixest takes the t with G - 1 degrees of freedom with instruments too. Without
# `small`, Stata takes the normal.
by_group <- feols(y ~ x1 + x2 + x3 | d ~ z1 + z2, other, cluster = ~g)
from_t <- 2 * pt(-abs(tstat(by_group)), length(unique(other$g)) - 1)
if (max(abs(pvalue(by_group) - from_t)) > 1e-9) stop("fixest does not take the t with G - 1")
if (!grepl(sprintf("with 12 groups, the critical value at 5%% is %.2f", qt(0.975, 11)), page, fixed = TRUE)) {
  stop("the page has another critical value")
}

# With two groupings, ivreg2 leaves an eigenvalue below zero as it comes out, and so does fixest
# with vcov_fix = FALSE.
fit_iv <- feols(y ~ x1 + x2 + x3 | d ~ z1 + z2, other)
as_it_comes <- function(...) {
  sqrt(diag(suppressWarnings(vcov(fit_iv, vcov = ~g + yr, vcov_fix = FALSE, ...))))
}
command <- "ivreg2 y x1 x2 x3 (d = z1 z2), cluster(g yr)"
same("fixest, ssc = none, vcov_fix = FALSE", as_it_comes(ssc = none), command)
same("fixest, vcov_fix = FALSE", as_it_comes(), paste(command, "small"))

command <- "regress y x1 x2, vce(cluster a b)"
same("fixest, ssc = ssc(G.df = \"conventional\")",
     errors(y ~ x1 + x2, regress_two, cluster = ~a + b, ssc = own), command)
same("sandwich, fix = TRUE", sqrt(diag(vcovCL(fit, cluster = both, fix = TRUE))), command)
apart("fixest, as it is", errors(y ~ x1 + x2, regress_two, cluster = ~a + b), command)

command <- "regress y x1 x2 [aw=w], vce(cluster a b)"
same("fixest, ssc = ssc(G.df = \"conventional\"), weights = ~w",
     errors(y ~ x1 + x2, regress_two, cluster = ~a + b, ssc = own, weights = ~w), command)
same("sandwich", sqrt(diag(vcovCL(weighted, cluster = both))), command)

command <- "reghdfe y x, noabsorb vce(cluster g1 g2)"
same("fixest, as it is", errors(y ~ x, reghdfe_two, cluster = ~g1 + g2), command)
apart("sandwich, as it is",
      sqrt(diag(vcovCL(lm(y ~ x, reghdfe_two), cluster = reghdfe_two[c("g1", "g2")]))), command)

command <- "newey y d x1 x2 x3, lag(4)"
same("sandwich, NeweyWest(prewhite = FALSE, adjust = TRUE)",
     sqrt(diag(NeweyWest(long, lag = 4, prewhite = FALSE, adjust = TRUE))), command)
apart("sandwich, NeweyWest() as it is", sqrt(diag(NeweyWest(long, lag = 4))), command)
