# What Stata 18 gave, against what the key says to write in R. The data and the numbers of Stata come
# from the tests of StatsPAI: see stata18/README.md.
#
#   Rscript r/requirements.R
#   Rscript r/stata18.R

if (dir.exists(".rlib")) .libPaths(c(".rlib", .libPaths()))
suppressMessages(library(fixest))
library(sandwich)

gave <- read.csv("stata18/gave.csv")
regress_two <- read.csv("stata18/regress_two.csv")
reghdfe_two <- read.csv("stata18/reghdfe_two.csv")
other <- read.csv("stata18/other.csv")
other <- other[order(other$t), ]

same <- function(what, got, command) {
  stata <- gave[gave$command == command, ]
  if (!nrow(stata)) stop("Stata did not run ", command)
  names(got) <- sub("^\\(Intercept\\)$", "_cons", names(got))
  off <- max(abs(got[stata$coefficient] / stata$std_err - 1))
  if (is.na(off) || off > 1e-9) stop(what, " is off by ", signif(off, 2), " from ", command)
  cat(sprintf("%-58s as %s\n", what, command))
}

# When an eigenvalue of the variance comes out below zero, Stata sets it to zero. fixest does it too,
# and says so in a message. In sandwich you have to ask for it, with fix = TRUE.
errors <- function(...) suppressWarnings(suppressMessages(se(feols(...))))
own <- ssc(G.df = "conventional")
fit <- lm(y ~ x1 + x2, regress_two)
weighted <- lm(y ~ x1 + x2, regress_two, weights = w)
both <- regress_two[c("a", "b")]
long <- lm(y ~ d + x1 + x2 + x3, other)

command <- "regress y d x1 x2 x3, vce(cluster g)"
same("fixest", errors(y ~ d + x1 + x2 + x3, other, cluster = ~g), command)
same("sandwich", sqrt(diag(vcovCL(long, cluster = other$g))), command)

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
binary <- read.csv("stata18/logit.csv")
yes <- glm(bb ~ x1 + sec0, binomial, binary, control = list(epsilon = 1e-14))
same("sandwich, after glm", sqrt(diag(vcovCL(yes, cluster = binary$cl))),
     "logit bb x1 sec0, vce(cluster cl)")

command <- "regress y x1 x2, vce(cluster a b)"
same("fixest, ssc = ssc(G.df = \"conventional\")",
     errors(y ~ x1 + x2, regress_two, cluster = ~a + b, ssc = own), command)
same("sandwich, fix = TRUE", sqrt(diag(vcovCL(fit, cluster = both, fix = TRUE))), command)

command <- "regress y x1 x2 [aw=w], vce(cluster a b)"
same("fixest, ssc = ssc(G.df = \"conventional\"), weights = ~w",
     errors(y ~ x1 + x2, regress_two, cluster = ~a + b, ssc = own, weights = ~w), command)
same("sandwich", sqrt(diag(vcovCL(weighted, cluster = both))), command)

command <- "reghdfe y x, noabsorb vce(cluster g1 g2)"
same("fixest, as it is", errors(y ~ x, reghdfe_two, cluster = ~g1 + g2), command)

command <- "newey y d x1 x2 x3, lag(4)"
same("sandwich, NeweyWest(prewhite = FALSE, adjust = TRUE)",
     sqrt(diag(NeweyWest(long, lag = 4, prewhite = FALSE, adjust = TRUE))), command)
