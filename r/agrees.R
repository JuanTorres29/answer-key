# Runs the published examples of a key on a function of yours. It needs the package jsonlite.
#
#   source("https://raw.githubusercontent.com/JuanTorres29/answer-key/main/r/agrees.R")
#
#   my_cox <- function(time, event, X) {
#     s <- survival::coxph(survival::Surv(time, event) ~ X, ties = "breslow")
#     list(coef = coef(s), std_err = sqrt(diag(vcov(s))))
#   }
#   agrees(my_cox, "cox_regression")
#
# The function takes the arguments of the method in the order of methods/<method>.py, and gives a
# list with some of its outputs, or all. If they agree, the answer is TRUE. If not, it stops and says
# which numbers do not agree and, when it is one of those in the key, which other accepted
# convention the function follows.
#
# It knows the nine methods whose data can be given away. The laws can only be run from Python.

ANSWER_KEYS <- "https://raw.githubusercontent.com/JuanTorres29/answer-key/main/keys/examples.json"

agrees <- function(f, method, keys = ANSWER_KEYS) {
  known <- jsonlite::fromJSON(keys, simplifyDataFrame = FALSE)
  if (!method %in% names(known)) {
    stop("There is no key for ", method, ". There is one for ", toString(names(known)), ".")
  }
  problems <- character()
  for (example in known[[method]]$examples) {
    got <- lapply(do.call(f, unname(example$arguments)), as.numeric)
    asked <- intersect(names(example$published), names(got))
    if (!length(asked)) {
      stop("The function gives none of these: ", toString(names(example$published)), ".")
    }
    for (name in asked) {
      text <- example$published[[name]]
      if (length(got[[name]]) != length(text)) {
        problems <- c(problems, paste0(
          example$name, ": ", name, " has ", length(got[[name]]), " values, published ", length(text)
        ))
        next
      }
      # half a unit of the last digit that was printed, and a little more for what is rounded twice
      decimals <- ifelse(grepl(".", text, fixed = TRUE), nchar(sub(".*\\.", "", text)), 0)
      off <- which(!(abs(got[[name]] - as.numeric(text)) <= 0.55 * 10^-decimals))
      problems <- c(problems, sprintf(
        "%s: %s is %s, published %s", example$name, name, signif(got[[name]][off], 7), text[off]
      ))
    }
    if (!length(problems)) next
    for (other in example$others) {
      shared <- intersect(names(other$gives), asked)
      # two programs that search for the same number do not stop at the same digit
      same <- vapply(shared, function(name) {
        isTRUE(all.equal(got[[name]], as.numeric(other$gives[[name]]), tolerance = 2e-3))
      }, NA)
      if (length(shared) && all(same)) {
        problems <- c(problems, paste0(
          "It follows another convention. ", other$name, ". ", other$who
        ))
        break
      }
    }
  }
  if (length(problems)) stop(paste0("\n- ", problems, collapse = ""), call. = FALSE)
  TRUE
}
