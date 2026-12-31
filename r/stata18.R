# Errors clustered by two variables: what Stata 18 gave, against what the key says to write in R.
#
# We do not have Stata. The authors of StatsPAI (MIT license) made these 600 rows and ran in Stata 18
#
#   regress y x1 x2, vce(cluster a b)
#   regress y x1 x2 [aw=w], vce(cluster a b)
#   vcemway regress y x1 x2, cluster(a b) vmcfactor(minimum)
#
# The first two give each part of the variance its own factor. The third gives one factor to the
# three, as reghdfe does. The numbers of Stata are those in the tests of StatsPAI:
# https://github.com/brycewang-stanford/StatsPAI/blob/0f1a33a5b4b56e3062f26eed6c11e23b5e95da18/tests/test_b6_regress_twoway_cluster_df.py
#
#   Rscript r/requirements.R
#   Rscript r/stata18.R

if (dir.exists(".rlib")) .libPaths(c(".rlib", .libPaths()))
suppressMessages(library(fixest))
library(sandwich)

rows <- read.csv("r/stata18.csv")
own <- c(7.3150587512089, 0.050112202130134, 2.7135526626085)
weighted <- c(7.4047107866246, 0.078623974918422, 3.0619244055743)
one <- c(7.3446845861699, 0.051200815525734, 2.6870678937299)

same <- function(what, got, stata) {
  off <- max(abs(unname(got) / stata - 1))
  if (off > 1e-9) stop(what, " is off by ", signif(off, 2))
  cat(sprintf("%-62s as Stata 18\n", what))
}

# With these eight groups an eigenvalue of the variance comes out below zero. Stata sets it to zero.
# fixest does it too, and says so in a message. In sandwich you have to ask for it.
clustered <- function(...) suppressWarnings(suppressMessages(se(feols(y ~ x1 + x2, rows, ...))))
fit <- lm(y ~ x1 + x2, rows)
by_both <- rows[c("a", "b")]

same("fixest, ssc = ssc(G.df = \"conventional\")",
     clustered(cluster = ~a + b, ssc = ssc(G.df = "conventional")), own)
same("fixest, ssc = ssc(G.df = \"conventional\"), with weights",
     clustered(cluster = ~a + b, ssc = ssc(G.df = "conventional"), weights = ~w), weighted)
same("fixest, as it is: one factor for the three parts",
     clustered(cluster = ~a + b), one)
same("sandwich, fix = TRUE", sqrt(diag(vcovCL(fit, cluster = by_both, fix = TRUE))), own)
same("sandwich, with weights",
     sqrt(diag(vcovCL(lm(y ~ x1 + x2, rows, weights = w), cluster = by_both))), weighted)
