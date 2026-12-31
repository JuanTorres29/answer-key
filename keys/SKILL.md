---
name: answer-key
description: "Published numbers, conventions and laws for 16 statistical methods. Use it when you write, run, test or review code for one of these, or when two programs do not give the same number. Kaplan-Meier survival curve with Greenwood standard errors; Log-rank test of two groups; Cox regression with Efron's handling of ties; Intraclass correlation for absolute agreement, two-way random effects; Random-effects meta-analysis, DerSimonian and Laird; Mantel-Haenszel common odds ratio, Robins-Breslow-Greenland interval; Mean of a stratified random sample; Mean of a one-stage cluster sample; Mean of a one-stage cluster sample, post-stratified; Least squares with standard errors clustered by group; Least squares with standard errors clustered in two ways; Least squares with Newey-West standard errors; Chain-ladder reserves with Mack's standard errors; One-year risk of the chain-ladder reserves (Merz and Wuthrich); Buhlmann-Straub credibility premiums; Benjamini-Hochberg adjusted p-values."
---

# How to use an answer key

A key holds what is known about a statistical method from sources that do not depend on who wrote
the code under test: published numbers, the conventions on which two right programs part ways, and
laws that hold on any data. Read the key of the method before you write anything.

1. **Say that there was a choice.** Say it in the answer, not only in a comment of the code, and
   even if nobody asks: which convention the code follows, that others are accepted and give
   another number, and what to write to follow one of them. A manual that says it is not enough:
   whoever asked has not read it.
2. **To get the number of another program,** find both in the table of what to write in each one.
   Two options with the same name may not be the same method. If the table says that there is no
   option, say so, and do not offer the nearest one as if it were equal. For a standard error of
   Stata that has to come out of R, look first in [stata_in_r.md](stata_in_r.md).
3. **Test with the published numbers and with the laws,** and not with numbers that you worked out
   from the same code.
4. **If the code and the key do not agree,** find first which convention the code follows. Do not
   loosen the test and do not change the key.
5. **Say what you did not check.**

| Method | Key |
| --- | --- |
| Kaplan-Meier survival curve with Greenwood standard errors | [kaplan_meier/ANSWER_KEY.md](kaplan_meier/ANSWER_KEY.md) |
| Log-rank test of two groups | [logrank_test/ANSWER_KEY.md](logrank_test/ANSWER_KEY.md) |
| Cox regression with Efron's handling of ties | [cox_regression/ANSWER_KEY.md](cox_regression/ANSWER_KEY.md) |
| Intraclass correlation for absolute agreement, two-way random effects | [icc_agreement/ANSWER_KEY.md](icc_agreement/ANSWER_KEY.md) |
| Random-effects meta-analysis, DerSimonian and Laird | [random_effects/ANSWER_KEY.md](random_effects/ANSWER_KEY.md) |
| Mantel-Haenszel common odds ratio, Robins-Breslow-Greenland interval | [mantel_haenszel/ANSWER_KEY.md](mantel_haenszel/ANSWER_KEY.md) |
| Mean of a stratified random sample | [stratified_mean/ANSWER_KEY.md](stratified_mean/ANSWER_KEY.md) |
| Mean of a one-stage cluster sample | [cluster_mean/ANSWER_KEY.md](cluster_mean/ANSWER_KEY.md) |
| Mean of a one-stage cluster sample, post-stratified | [poststratified_mean/ANSWER_KEY.md](poststratified_mean/ANSWER_KEY.md) |
| Least squares with standard errors clustered by group | [ols_cluster/ANSWER_KEY.md](ols_cluster/ANSWER_KEY.md) |
| Least squares with standard errors clustered in two ways | [ols_two_way_cluster/ANSWER_KEY.md](ols_two_way_cluster/ANSWER_KEY.md) |
| Least squares with Newey-West standard errors | [newey_west/ANSWER_KEY.md](newey_west/ANSWER_KEY.md) |
| Chain-ladder reserves with Mack's standard errors | [mack_chain_ladder/ANSWER_KEY.md](mack_chain_ladder/ANSWER_KEY.md) |
| One-year risk of the chain-ladder reserves (Merz and Wuthrich) | [one_year_reserve_risk/ANSWER_KEY.md](one_year_reserve_risk/ANSWER_KEY.md) |
| Buhlmann-Straub credibility premiums | [buhlmann_straub/ANSWER_KEY.md](buhlmann_straub/ANSWER_KEY.md) |
| Benjamini-Hochberg adjusted p-values | [benjamini_hochberg/ANSWER_KEY.md](benjamini_hochberg/ANSWER_KEY.md) |
