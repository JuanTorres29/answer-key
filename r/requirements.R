# Installs, in a folder of the project, the R packages that r/packages.R looks at, as they were
# on 24 December 2026.
#
#   Rscript r/requirements.R

dir.create(".rlib", showWarnings = FALSE)
.libPaths(c(".rlib", .libPaths()))
wanted <- c(
  "actuar", "ChainLadder", "estimatr", "fixest", "haven", "irr", "jsonlite", "metafor",
  "sandwich", "survey", "survival", "testthat"
)
missing <- setdiff(wanted, rownames(installed.packages()))
if (length(missing)) {
  from <- Sys.getenv("CRAN", "https://packagemanager.posit.co/cran/2026-12-24")
  install.packages(missing, lib = ".rlib", repos = from)
}
for (name in wanted) cat(name, as.character(packageVersion(name)), "\n")
