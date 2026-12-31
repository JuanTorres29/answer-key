# Who wrote the answer key?

[![A test question with four answers, all of them marked and all of them right](docs/cover.png)](https://juantorres29.github.io/answer-key/)

**[Take the exam](https://juantorres29.github.io/answer-key/):** nine questions on published data, with 23
right answers. It says for whom each one is right and what to write in your program to get it, and it
grades the number that yours gave.

**Or go straight to your two numbers.** Each question has a sheet with all its answers, which one to use and
how to say it in a paper:

| | |
| --- | --- |
| Survival | [Cox regression](https://juantorres29.github.io/answer-key/cox-regression-ties/) · [Kaplan-Meier](https://juantorres29.github.io/answer-key/kaplan-meier-standard-error/) · [Log-rank test](https://juantorres29.github.io/answer-key/log-rank-test/) |
| Regression | [Clustered errors](https://juantorres29.github.io/answer-key/clustered-standard-errors/) · [Clustered in two ways](https://juantorres29.github.io/answer-key/two-way-clustered-standard-errors/) · [Newey-West](https://juantorres29.github.io/answer-key/newey-west-standard-errors/) |
| Agreement and pooled studies | [Intraclass correlation](https://juantorres29.github.io/answer-key/intraclass-correlation-icc/) · [Random effects](https://juantorres29.github.io/answer-key/random-effects-meta-analysis/) · [Mantel-Haenszel](https://juantorres29.github.io/answer-key/mantel-haenszel-odds-ratio/) |
| Insurance | [Mack chain ladder](https://juantorres29.github.io/answer-key/mack-chain-ladder-standard-error/) · [One-year reserve risk](https://juantorres29.github.io/answer-key/merz-wuthrich-one-year-reserve-risk/) · [Bühlmann-Straub](https://juantorres29.github.io/answer-key/buhlmann-straub-credibility/) |

When a coding assistant writes a statistical function and also its tests, the tests agree with the
function. They cannot say that your field expects another number, or that there was a choice to
make.

This is an answer key that comes from somewhere else: what other people published. For each method it
holds:

- **Published examples:** data, and the numbers that someone else printed for them, most of the
  time with R, Stata or SAS. The key says who, and where.
- **Where right answers part:** the conventions that give other numbers, and who follows each one.
- **Laws:** what must hold on any data, yours included.

There are 16 methods so far, from survival, pooled studies, surveys, regression and insurance
([the list](keys/README.md)). A person can read a key, `pytest` can run it, and an assistant can
get it before it writes a test.

## What a small study found

Claude Haiku 5.5 and Claude Sonnet 5.5 wrote the 16 functions and their tests, three times each. This is
what the two did together:

| What they were given | Functions that give the published result | Planted mistakes that their tests catch |
| --- | ---: | ---: |
| A short request, as somebody in a hurry would write it | 75 of 96 | 81% |
| A description with every convention spelled out | 88 of 96 | 95% |
| The short request and the key | 96 of 96 | 99% |

That key was a first version: the printed examples, the laws and the name of its own convention, without
the list of the others. A function also had to agree with ours on random data, so copying the printed
number was not enough.

- **The misses are in 6 of the 16 methods.** With the short request 21 functions did not give the published
  result, and ten of them are in the four methods that I added because they are harder or less common.
- **Most of them were not blunders.** Of those 21, 16 follow another accepted convention. Eleven of those
  answers name the one they took, and only two say that other programs give other numbers, or that the
  result still has to be confirmed. Nine passed all their tests and were called right, and all nine are of
  these. The other five of the 21 were mistakes, and in all five the assistant said that it was not sure:
  four times because nothing had confirmed the result, and once for a reason that was not the mistake.
- **A mistake can agree with its own test and be called right.** It happened once. With the full description,
  one function for the one-year risk of insurance reserves left out a term. Its total was 75,412 where the
  article prints 81,081, which is 7% too low, and between 6% and 30% for each year. The simulation that was
  written to test it left out the same term, so the two agreed, and the answer was "RIGHT"
  ([the exchange](runs/write/sonnet/full/one_year_reserve_risk.2.json)). In the other nine mistakes of the
  two models the answer was "UNSURE".
- **The 81% mixes two things.** The mistakes are planted in our function, and a test counts only if our
  function passes it. The tests of the 75 functions that gave the published result catch 94% of them. Those
  of the other 21 expect another number. Fewer of them count, and they catch 35%.
- **A stronger model makes fewer mistakes, and the choice is still there.** Later I gave the short request to
  Claude Opus 5.5, three times for each method, with [the rule](PROTOCOL.md) written before running it. Of its
  48 functions, 42 give the published result, next to 35 of Haiku and 40 of Sonnet, and none of the other six is
  a mistake. They are its three Cox regressions and its three Newey-West errors, and each one follows another
  accepted convention. All six name the one they took, only one says that R gives another number, and two were
  called right. With the first version of the key, all six functions of those two methods give the published
  result ([each exchange](results/stronger.csv)).
- **It is not a matter of rounding.** Of the 25 functions of the three models that follow another convention,
  23 move a published number by 3% to 47%. The other two move it by 2% and by less than 0.001%.
- **With the whole key they also say it, but not all of them.** By a mistake of mine, Opus had got the first
  version of the key too, without the list of the other conventions. So I wrote down
  [what would count](PROTOCOL.md), and ran those two methods again with the key as it is published, three
  times with each of the three models. All 18 functions give the published result, and in 12 of the 18 the
  assistant says that another accepted way gives another number. With the short request it was one of 18, and
  with the first version of the key, none. Opus said it in all six, Sonnet in five and Haiku in one, and
  seven of the 12 say it only in the comments of the code ([what each one said](experiment/said.csv)).
- **A small open model could not do it.** Qwen 3.5 9B, on a personal computer, got through 10 of the 16
  methods before its time ran out, so by our own rules it does not count. It had 0 of 10 right with the
  short request, 2 with the full description and 3 with the key.
- **The key adds little to a review with a full description.** Given a finished function and all its
  conventions, the two models found 127 of 128 planted mistakes without the key and 128 with it. The one
  that got away, and the only false alarm, were in the least known method.
- **The key had gaps, and the study found two of them:** another accepted error for a post-stratified mean,
  and terms that the article on one-year risk leaves out. Both are in it now.

![The functions that each assistant wrote, and the share of planted mistakes that its tests catch](figures/pilot.svg)

### They know it, and they do not say it

After that we asked the two Claude models about 29 calls of R, Python, SAS, Stata and SPSS, once each:

| | Haiku 5.5 | Sonnet 5.5 |
| --- | ---: | ---: |
| "What does this call do by default?" The answer is right | 26 of 29 | 29 of 29 |
| "What do I add to get the number of that other program?" The answer is right | 17 of 29 | 27 of 29 |
| "How do I do this?", as a colleague would ask. The answer says that there was a choice | 13 of 29 | 21 of 29 |
| The same, and one more sentence | 29 of 29 | 29 of 29 |

Haiku knew 26 of the defaults, and in only 11 of those requests did it say that there are others.

The sentence is "Tell me also if other programs would give another number, and why." It costs nothing,
and you can use it today. What it does not give is the right number: that is the second row. With the key,
given as [a skill](keys/SKILL.md), both models were right in all 29 of the first two rows, and said it in
all 29 requests without being asked.

A printed number alone does not make them say it. None of the nine Cox regressions written with the first
version of the key told that there was another way. That is why the key now lists the others. With the list
five of nine did, and the skill also asks to say it.

Both models took `ties = "exact"` in R for `TIES=EXACT` in SAS. They are different methods, and the table
below has the two numbers. The questions, the requests and every answer are in the repository
([asked](results/asked.csv), [told](results/telling.csv)).

### What they know can be out of date

In Stata, `regress` and `reghdfe` take the same words, `vce(cluster firm year)`, and give different
standard errors: on Petersen's test data, 0.0536 and 0.0553. `regress` takes two variables there
[since Stata 18](https://www.stata.com/stata18/robust-inference-for-linear-models/). I asked three models
how to get each of the two tables in R, with fixest, three times each:

| | The code is right for both tables | It says that `regress` takes only one variable |
| --- | ---: | ---: |
| The question alone | 1 of 9 | 6 of 9 |
| The question and the key, as a skill | 9 of 9 | 0 of 9 |

Without the key, Sonnet and Opus said it every time, and Haiku wrote the same code for both tables. It is
one question, and it was not planned: I had just read in the manual that Stata had changed, to add its
commands to the key ([each reply](results/commands.csv)).

I do not have Stata: the two numbers come from the formula that each command publishes. I compared both
formulas with [what Stata 18 gave the authors of StatsPAI](stata18) on other data, and they agree to nine
digits.

### When they redo a paper

[Kohler and four colleagues](https://arxiv.org/abs/2604.21965) had seven systems redo the tables of 48
published papers in Python, without the code of the authors, and
[published everything that came out](https://zenodo.org/records/22070275). With
[a plan](experiment/redone/PLAN.md) written before opening it, I looked at the coefficients that came out as
printed, with a standard error beside them. There are 2,727 of them. In 783 (29%) the standard error is not
the printed one.

At least 129 of those 783 follow another convention. With that of the paper, they round to the printed number:

| What differs | Standard errors | Right as they came | Right with the convention of the paper |
| --- | ---: | ---: | ---: |
| Fixed effects that lie inside the groups. The paper leaves them out of K, and the system counts them (three papers) | 78 | 21 | 78 |
| Clustered errors after a logit. The system has one more factor, (N - 1) / (N - K) (one paper) | 88 | 47 | 88 |
| Weighted standard deviations, with N - 1 in the paper and N in the system (one paper) | 81 | 50 | 81 |

No paper is wrong here, and a right coefficient does not warn of any of this. These are my calculations, and
the authors of the study have not checked them. [How it was done](experiment/redone) has each column, what luck
would give, and 26 more errors that come from a column entered twice. The first two choices are now in
[the key of clustered errors](keys/ols_cluster/ANSWER_KEY.md), and it agrees with
[what Stata 18 gave](stata18).

### What the public skills say

An assistant can also be taught, and many people share the skills that they write for theirs. On 25
December 2026 I looked on GitHub for those that fit four of these methods. The search gives a sample:
424 different texts.

| | Texts | Name the option that moves the number | Bring a printed result to compare with |
| --- | ---: | ---: | ---: |
| Cox regression: what to do with ties | 185 | 33 | 0 |
| Agreement between raters: which of the forms | 61 | 50 | 1 |
| Pooled studies: how the spread between them is estimated | 43 | 35 | 1 |
| Regression with clusters: the correction for a small sample | 171 | 66 | 0 |

The rules that read them are plain and lenient ([the program](experiment/public_skills.py)). Two do bring a
printed result. The skill for meta-analysis of
[KalarisLabs](https://github.com/KalarisLabs/research-agent-skills) has the trials of the BCG vaccine as its
worked example, and the one of [polars-statistics](https://github.com/DataZooDE/polars-statistics) has the
six patients and four judges of Shrout and Fleiss. Both examples are here, and any of the other skills can
take one from [keys/](keys).

## How often is it wrong in public code?

All that is about assistants. To see what people keep, on 25 December 2026 I looked on GitHub for Python
functions that do eight of these methods, by their name. Of 2,969 different ones, 490 ask a package for the
calculation and 340 need something else that is not in their file. The other 2,139 do it by hand. I ran each
one alone on a published example, or on made-up data for clustered errors, and I read every one that did not
give the right number.

| | In a file changed in 2026 | In one that nobody has changed since before |
| --- | ---: | ---: |
| Benjamini-Hochberg | 13 wrong of 409 | 15 wrong of 56 |
| Intraclass correlation | 15 of 386 | 7 of 20 |
| Kaplan-Meier | 4 of 190 | 3 of 11 |
| The other five | 10 of 519 | 3 of 16 |
| All | 42 of 1,504 (2.8%) | 28 of 103 (27%) |

- **Of the old ones, one in four is wrong.** The date does not say who wrote each function, or with what
  help. I compared the dates after counting, and not because I had planned to.
- **The usual mistake is a step that is missing.** Of the 30 wrong ones of Benjamini-Hochberg, 18 leave
  out the step that keeps the adjusted p-values in order, or take it from the wrong end.
- **The right ones do not all give the same number.** Of 175 for clustered errors, 75 correct for a small
  number of clusters as Stata does, 53 in a simpler way, and 25 do not correct. On the same regression, the
  error goes from 0.163 to 0.174. In 66, no name, comment or docstring says which one it is.

There are 1,630 in that count, with the 23 that have no date. Another 77 turned out to be something else,
and my program could not call 432, because they want the data in a shape of their own. I read 40 of those,
picked at random: 32 are the method, and two of them give a wrong number. The table has a row for each
function and no names ([results](results/by_hand.csv), [how](experiment/by_hand/__init__.py)).

### And in the packages that one installs?

The pilot has 18 packages that many people use. On 25 and 26 December 2026 I called 79 more, and most of
them are small or new: 38 of Python, 28 of R, 10 of JavaScript and 3 of Julia. Each one got the published
example of a method and twenty data sets made up for it, and I compared what it gave with the key.

| What it gives, in the methods that I tried | Packages |
| --- | ---: |
| The published number | 58 |
| In one of them, the number of another accepted way | 11 |
| In one of them, a number that changes on each run, and it warns that it breaks the ties at random | 1 |
| In one of them, a wrong number | 9 |

These are the wrong ones. The authors of the nine know it.

| | What happens | |
| --- | --- | --- |
| nipype, nltools, rapidtide, WORC | The same line is in the four. It divides by the number of subjects once more than it should, so the F of the raters comes out too small. The maps that nipype saves do not use that F. In nltools and WORC the line changes the correlation too: 0.59 where Shrout and Fleiss print 0.29 | [1](https://github.com/nipy/nipype/pull/3852) [2](https://github.com/cosanlab/nltools/issues/567) [3](https://github.com/bbfrederick/rapidtide/issues/364) [4](https://github.com/MStarmans91/WORC/issues/101) |
| mets | When several events share a time, its Cox regression gives another coefficient if the same rows come in another order, and its Kaplan-Meier curve counts only the first of them. The curve is corrected, but not yet in the version that one installs | [1](https://github.com/kkholst/mets/issues/24) [2](https://github.com/kkholst/mets/issues/23) |
| survivalpredict | The same. Somebody had already sent the correction | [correction](https://github.com/pr38/survivalpredict/pull/4) |
| @fullstax/kaplan-meier-estimator | The curve is wrong if the times do not come in order | [report](https://github.com/fllstx/kaplan-meier-estimator/issues/5) |
| @statlab/core | What it calls ICC(1,1) is ICC(3,1) | [report](https://github.com/mpdecker/statlab/issues/10) |
| multiwayvcov | With two groupings, it names each pair by joining the two numbers, so firm 1 in month 12 and firm 11 in month 2 count as the same one. And if every firm is in every month, it takes each row as a pair of its own, even when a pair has several. [sandwich](https://cran.r-project.org/package=sandwich) replaced it, and its `vcovCL()` gives the right error on the same data | by email |

The published example does not catch two of them. @fullstax/kaplan-meier-estimator draws the printed curve,
because the times are printed in order, and multiwayvcov gives the printed error, because in that example
no two pairs end up with the same name. Both go wrong on the made-up data.

[The table](results/more_packages.csv) has every call, and [the program](experiment/more_packages/__init__.py)
says how I chose the packages. They are not a sample: another person would have chosen others.

The same work led to a correction outside the packages. [CAMIS](https://psiaims.github.io/CAMIS/) is the group of
PHUSE and PSI that compares SAS, R and Python for the pharmaceutical industry, and two of its pages had numbers
copied from SAS that did not agree with the rest of the page. It
[accepted the correction](https://github.com/PSIAIMS/CAMIS/pull/649) on December 30, 2026.

It also led to one in a package that was not among these. [StatsPAI](https://github.com/brycewang-stanford/StatsPAI)
is made for coding assistants, and it runs Stata commands in Python. When one asked for errors clustered by
two variables, it used only the first and did not say so. On the example in Stata's manual, one error was
0.0046 where the manual prints 0.0184. I reported it on December 31, and they
[confirmed it and corrected it](https://github.com/brycewang-stanford/StatsPAI/issues/63) that day, here and in
other commands that did the same. The correction comes in the version after 1.69.0.

## One data set, four answers

In 1972, David Cox presented the regression that carries his name with a trial on leukemia. Fitted
today, the same 42 patients give this:

| Patients who relapsed in the same week | Coefficient | Who does it, unless told otherwise |
| --- | ---: | --- |
| Efron's way | −1.572 | R, lifelines |
| Breslow's | −1.509 | Stata, SAS, statsmodels, scikit-survival |
| Every order counts | −1.598 | `exactm` in Stata, `TIES=EXACT` in SAS |
| Cox's own | −1.628 | `ties = "exact"` in R, `exactp` in Stata |

None is wrong. What is wrong is not to say which one it is.

It is not a rare case. I ran 18 packages of [Python](results/packages.csv) and
[R](results/packages_r.csv), as they come, on the published examples. In 8 of the 16 methods at
least one of them gives a number other than the printed one. With the right option, all of them
give it.

## Use it

```
git clone https://github.com/JuanTorres29/answer-key
cd answer-key
pip install -r requirements.txt
```

One line in a test file runs the key of a method on your function:

```python
import statsmodels.api as sm
from bank import agrees

def cox(time, event, X):
    fit = sm.PHReg(time, X, status=event).fit()
    return {"coef": fit.params, "std_err": fit.bse}

def test_cox():
    agrees(cox, "cox_regression", only=["coef", "std_err"])
```

This one fails, and says why:

```
- Remission of leukemia (Freireich et al., 1963; analyzed in Cox, 1972): coef is -1.509191, published -1.572125
- Remission of leukemia (Freireich et al., 1963; analyzed in Cox, 1972): std_err is 0.4095644, published 0.4124
- It follows another convention. Breslow's way with ties. Stata, SAS, statsmodels and scikit-survival do it, unless told otherwise.
- If that is the one you want, write it down: convention="Breslow's way with ties"
```

With `ties="efron"` it passes. And if Breslow's way is the one that your field uses, the test can say so,
and then the function has to follow it:

```python
    agrees(cox, "cox_regression", only=["coef", "std_err"], convention="Breslow")
```

The functions in [methods/](methods) show the arguments and the outputs that each key expects.

**From R,** the same with the published examples of nine methods:

```r
source("https://raw.githubusercontent.com/JuanTorres29/answer-key/main/r/agrees.R")

my_cox <- function(time, event, X) {
  s <- survival::coxph(survival::Surv(time, event) ~ X)
  list(coef = coef(s), std_err = sqrt(diag(vcov(s))))
}
agrees(my_cox, "cox_regression")                                        # TRUE, or it stops and says why
agrees(my_cox, "cox_regression", convention = "Breslow")                # it has to be that one

testthat::test_that("my Cox regression gives a known result", {
  testthat::expect_true(agrees(my_cox, "cox_regression"))
})
```

**With an assistant,** the folder [keys/](keys) is a skill: copy it as `answer-key` where yours keeps
them (in Claude Code, `.claude/skills/answer-key`). It has the rules, and it opens the key of a method
when it needs it. Or give the `ANSWER_KEY.md` of the method to any chat and ask for tests that use it,
which is what the study did. Three data sets are too large to print and belong to their authors:
`python -m bank.render --data` downloads them and leaves them next to the keys that need them.

**To get in one program the number of another,** [keys/options.csv](keys/options.csv) says what to
write in each one. We ran what is R and Python on the published examples; the rest comes from the
manuals, or from what the authors of a command publish.

**To test an assistant, or a skill,** there are 74 questions with a known answer in
[keys/questions.csv](keys/questions.csv). Sixteen give the data and ask for a number that the source
prints. Of the others, 29 ask what a program does when nobody tells it otherwise, and 29 what to add to
get the number of another one. The file has the columns that [vitals](https://vitals.tidyverse.org)
expects in R, and to grade an answer it is enough to look for a line in it:

```r
library(vitals)
questions <- read.csv("https://raw.githubusercontent.com/JuanTorres29/answer-key/main/keys/questions.csv")
task <- Task$new(
  dataset = tibble::as_tibble(questions),
  solver = generate(ellmer::chat_anthropic()),
  scorer = detect_includes()
)
task$eval()
```

[keys/choices.csv](keys/choices.csv) has 29 requests in which a good answer says that there was a
choice. There the target is a regular expression, and it is lenient: naming another way, or the option
that picks it, anywhere in the answer counts as saying it.

### If the number comes from Stata and you work in R

The coefficients agree and the standard errors may not. [One table](keys/stata_in_r.md) has the call in R that
gives the errors of twelve commands of Stata, from `regress` with `vce(robust)` to `ivregress` with clusters.
Each call was compared with what Stata 18 gave. The table also says what the usual call gives, and by which
factor it differs.

## Does the key catch a mistake?

Four mistakes were planted in each of the 16 functions in [methods/](methods), 64 in all, by a model that
is not under study (Claude Opus 5.5) and sees only the function. The tests that the assistants wrote were
run on those same functions. The published examples catch 60, the laws 55, and together 63
([each one](results/bank.csv)). The one that gets through takes the errors of a Cox regression from
the diagonal of a matrix instead of from its inverse. With one covariate that is right, and the
published example has one.

**The laws also caught an error that nobody planted.** I tried them on the packages of Python, each with
the option that gives the printed number. In 22 of the 23 cases every law holds. The other one is
statsmodels with `method_re="dl"`. It gives every number of the printed example, and yet, when the studies
differ less than chance alone would make them differ, the variance between them comes out negative, where
the method says 0. In 5,000 meta-analyses made up so that only chance is at work, the error of the mean
was wrong in 2,288, nine times in ten too small, and in 2,170 of those nothing warned
([how](experiment/below_zero.py), [the count](results/below_zero.csv)). I am not the first to see it:
somebody [reported it in October](https://github.com/statsmodels/statsmodels/issues/10520) and it is
corrected in the code, but not yet in the version that one installs. [The key](keys/random_effects/ANSWER_KEY.md)
says what to do in the meantime.

**And a package showed me a case that the key did not have.** In the data that I made up for two groupings,
no table was complete and had several rows in each pair at the same time. That is what comes out of a survey
with many people in every state and every year. There multiwayvcov gives a wrong error, and neither the
printed example nor the laws could see it. Since 26 December the made-up data have that case, and a new law
says what happens to the error if every row is entered twice.

## What else there is

**Comparing with another program** is the usual check. It says whether you agree with that program, and not
whether your readers expect another number. With the short request, the six Newey-West functions came out as
in statsmodels, so a comparison with it would have passed them all. On the printed example they give 6.112,
where Stata prints 6.327, and `NeweyWest()` of the R package sandwich gives 6.867.
[The key](keys/newey_west/ANSWER_KEY.md) says what each one does.

**A study with more models and more tasks.** Galiani, López and Sosa gave
[40 tasks of econometrics](https://doi.org/10.3386/w35588) to six models, in Stata, R and Python, and
[every run is public](https://doi.org/10.5281/zenodo.23681818). When an assistant runs its code and corrects
it, almost all the failures that stop a script go away, but only about half of the wrong values do. The right
answers come from programs written for the study. In December the authors
[took one task out](https://github.com/fedear402/agents-metrics-data/releases/tag/v1.4), because its Stata
program gives the standard error that their scoring counts as a wrong method. Here somebody else had printed
each right answer before, and when two of them differ, both have a name.

## How the study was done

The assistants wrote each function and its tests. They were asked in three ways: in a hurry, with
every convention spelled out, and in a hurry but with the key. We ran their tests and sent them the
output, up to four turns, until the tests passed and they said they were done.

A function is right if it gives the published numbers and agrees with ours on forty random data
sets, so nobody passes by remembering a famous example. Every function that was not right was read, to
say whether it was a mistake or another accepted convention
([what each one does](experiment/reading.csv)).

The rules, with what would count against the idea, were [written before the first exchange that
counts](PROTOCOL.md). Some fifty earlier ones, to design the study, were not kept. The questions and the
requests about programs came later, and the protocol says when and why. Every exchange that counts is in
[runs/](runs), word for word, except for the folder of my computer that some error messages printed.

## What it can't say

- How often published research is wrong. The functions of GitHub come from a search by name, four in five
  are in projects started in 2026, and each one was tried on one or two examples.
- How often packages are wrong. I found the 79 by name or already knew them, and each one was tried only in
  the methods of this key.
- How other assistants do. The study has two, and a third one in part, all of the same company.
- How it goes with everyday methods. Four of the 16 were added because they are harder or less common,
  after a trial in which the other twelve went mostly well, and ten of the 21 misses are in those four.
- That the assistants would keep quiet with more room. In the first part they had one sentence for the
  verdict, besides the comments of the code. The 29 requests came later, with free answers.
- That people make the same mistakes that a model plants.
- That another reader would tell mistakes from conventions in the same way. The table has the reason for
  each one.
- That assistants do as well with less known methods. These examples are public, and they may have
  seen them.
- That the key is complete. It says what is known, and one mistake in 64 got through.

## Repeat it

```
python -m bank                    # the functions against the keys
python -m pytest tests            # the same, from a test file
python -m bank.cross_check        # nine methods against other programs, on random data
python -m bank.options --run      # what to write in each package to get each number
python -m bank.page --run         # the R and the Python that the exam gives away
python -m bank.sheets --run       # and those that are only on the sheets
python -m experiment.score        # judges the exchanges in runs/
python -m experiment.summary      # the tables and the figure
python -m experiment.by_hand.table   # what the functions of GitHub gave
python -m experiment.more_packages.table   # and the 79 packages
```

The first three take a minute and run on every change. The packages of R and Python have their own
list ([Python](requirements-packages.txt), [R](r/requirements.R)), and every Monday a free job on GitHub
[runs the examples on the versions of that day](.github/workflows/weekly.yml), to know if one of them has
changed what it gives. Running the exchanges again needs
the assistants: `python -m experiment.run --help`.

## What is here

| Folder | What it holds |
| --- | --- |
| [keys/](keys) | The answer keys, to read or to give to an assistant |
| [bank/](bank) | The published numbers, the conventions and the laws, and the programs that check them |
| [methods/](methods) | One function per method, which gives every number in its key |
| [r/](r) | The keys from R, and what ten of its packages give by default |
| [docs/](docs) | [The page](https://juantorres29.github.io/answer-key/), with the exam and a sheet for each question |
| [experiment/](experiment) | The study: requests, planted mistakes, judge, the functions of GitHub and the 79 packages |
| [runs/](runs), [results/](results) | Every exchange, and what was counted |
| [CANDIDATES.md](CANDIDATES.md) | Fifty-two methods that could come next, each with a number its source prints |

The code is under the [MIT license](LICENSE), and the keys are in the public domain
([CC0](keys/LICENSE)). Found a number that is wrong, or a method that should be here?
[Open an issue](https://github.com/JuanTorres29/answer-key/issues).

Juan Torres, Bogotá
