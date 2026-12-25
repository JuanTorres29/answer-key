# Runs the rows of keys/options.csv that are R on the published examples, and checks that each one
# follows the convention that the table says.
#
#   Rscript r/requirements.R
#   python -m bank.export
#   Rscript r/options.R

.libPaths(c(".rlib", .libPaths()))
source("r/calls.R")
ssc <- fixest::ssc
examples <- jsonlite::fromJSON(".cache/examples.json", simplifyDataFrame = FALSE)
options <- read.csv("keys/options.csv", na.strings = character())

calls <- list(
  "cox_regression survival" = cox_survival,
  "icc_agreement irr" = icc_irr,
  "random_effects metafor" = meta_metafor,
  "ols_cluster sandwich" = cluster_sandwich,
  "ols_cluster fixest" = cluster_fixest,
  "ols_two_way_cluster sandwich" = two_way_sandwich,
  "ols_two_way_cluster fixest" = two_way_fixest,
  "newey_west sandwich" = newey_sandwich,
  "mack_chain_ladder ChainLadder" = mack_chainladder,
  "one_year_reserve_risk ChainLadder" = one_year_chainladder,
  "buhlmann_straub actuar" = credibility_actuar
)

# how far what a package gave is from what a convention gives, as a share of it
gap <- function(got, gives) {
  numbers <- lapply(gives, function(x) as.numeric(unlist(x)))
  shared <- Filter(function(k) {
    length(got[[k]]) == length(numbers[[k]]) && any(numbers[[k]] != 0)
  }, intersect(names(numbers), names(got)))
  if (!length(shared)) return(Inf)
  max(vapply(shared, function(k) {
    max(abs(as.numeric(got[[k]]) - numbers[[k]]) / (abs(numbers[[k]]) + 1e-12))
  }, 0))
}

for (i in which(options$language == "R")) {
  row <- options[i, ]
  add <- eval(parse(text = paste0("list(", row$add, ")")))
  as_text <- paste0(row$program, ", ", if (row$add == "") "as it is" else row$add)
  for (example in examples[[row$method]]) {
    got <- do.call(calls[[paste(row$method, row$program)]], c(list(example$arguments), add))
    far <- vapply(example$gives, function(gives) gap(got, gives), 0)
    nearest <- names(which.min(far))
    if (nearest != row$follows || min(far) > 2e-3) {
      stop(row$method, ", ", as_text, ": on ", example$name, " it follows \"", nearest,
           "\", off by ", signif(min(far), 2))
    }
  }
  cat(sprintf("%-22s %-58s %s
", row$method, as_text, row$follows))
}
