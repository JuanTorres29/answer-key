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
source("r/calls.R")
examples <- jsonlite::fromJSON(".cache/examples.json", simplifyDataFrame = FALSE)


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
