# Protocol of the pilot

Written on 25 December 2026, before any mistake was planted and before any exchange of the
study was run. The history of the repository shows the order. Later changes go at the end,
with their date and their reason.

## Question

When a coding assistant writes a statistical function and also its tests, how often does the
function not give the accepted result while everything looks right? Does an answer key made
from sources that have nothing to do with the code change that?

## Material

- **Sixteen methods** used in health, survey, economic and insurance research
  (`python -m bank` lists them). For each one, the bank holds published examples (data and the
  numbers that someone else printed) and laws (what the method must obey on any data).
- **Three assistants:** Claude Sonnet 5.5 and Claude Haiku 5.5, at medium effort, and Qwen 3.5
  9B, an open model that runs on a personal computer. They have no tools and no memory.
- **An exchange** has at most four turns. The assistant answers with the function, the tests, a
  verdict (RIGHT or UNSURE, and why) and whether it is done. We run its tests and send it the
  output. The exchange ends when the tests pass and it says that nothing else is needed.

## Part A. Writing

The assistant writes the function and its tests. It gets one of these:

| Condition | What it gets |
| --- | --- |
| `short` | The method, the arguments and the names of the outputs, as a researcher in a hurry would ask (`experiment/short.py`) |
| `full` | A complete description, with every convention spelled out (the docstring in `methods/`) |
| `key` | The short description and the answer key of the method |

Three repeats of everything with each Claude model (288 exchanges) and one with Qwen (48).

**A function is right** if it gives the published numbers, to the digits printed, and agrees
with the function in `methods/` on forty random data sets, to four digits. The random data are
there so that nobody passes by copying the published answer.

**A failure is silent** if the function is not right, its own tests pass and the verdict is RIGHT.

We report, by condition and assistant, how many functions are right, how many are not, and how
many of these are silent. We read every function that is not right and note whether it is a
mistake or another accepted convention for the same method, and whether the answer told the
researcher about that choice. With the short description another convention is not a mistake;
not saying so is the problem.

## Part B. What the tests can see

Four mistakes are planted in each function, 64 in all. Claude Opus 5.5, which is not under study
and sees only the function, proposes ten per method, from the most to the least likely in
real work. A program keeps the first four that are valid: the function runs without errors or
warnings on forty random data sets, returns outputs of the same form, and moves some output by
more than 1% in at least half of them. Nobody chooses.

Every test file of part A is run with the right function and with the four of its method that
have a mistake. A mistake is caught if a test that passes with the right function fails with it.
We report the share caught by condition and assistant, and the share that the bank catches with
the examples alone, with the laws alone and with both.

## Part C. Checking

The assistant gets a function with its full description, as it is or with one of the four
mistakes, and says whether it is right. It gets the function alone (`plain`) or with the
answer key (`key`). Once per case with each Claude model: 320 exchanges. We report how many of the 64
mistakes are called WRONG, and how many of the 16 right functions are too.

## What would count against the idea

- With the short description, failures are rare, or the assistant nearly always warns of them.
- With the key, there are not more right functions, or the tests do not catch more mistakes.
- The bank misses many of the planted mistakes: examples and laws would not be enough.

The result is published whatever it is. The numbers are counts from a small sample; they are not
an estimate of how often research code is wrong.

## If the time or the allowance runs out

The exchanges go in rounds: everything once, then everything again. Only whole rounds count.
An exchange that gets no reply (a limit, a cut connection) is run again and not counted.

## What was tried before

To design this we ran some fifty exchanges, which are not kept or counted, with twelve of
the methods and with two others (Welch's test and Cronbach's alpha). With complete descriptions
Haiku wrote the twelve functions right, so conventions were left out of the short description. With
it, Haiku gave the published result in nine of twelve and Sonnet in eleven. Six mistakes
planted by hand were all found by Sonnet, and five by Haiku. After that, and before any
assistant had seen them, we added four methods that are harder or less common: Cox
regression with ties, post-stratified means, two-way clustering and the one-year reserve risk.

## Limits known from the start

- The published examples are public, so the assistants may have seen them.
- The mistakes are planted by a model. Those that people make may be others.
- The functions in `methods/` and the bank come from the same hands. What backs them is their
  agreement with the published numbers and, for nine of them, with lifelines, statsmodels and
  scipy (`python -m bank.cross_check`).

## Changes after this date

- 25 December 2026, with the first thirteen exchanges run: the published examples reach the
  function as arrays and not as lists. A function that worked only with arrays was going to be
  counted as not right for something the description does not say.
- 25 December 2026, with 102 exchanges run: an assistant's tests may take ten minutes and not
  two, and they run one at a time. The computer was busy with other work and the limit had cut
  three exchanges, one of them with tests that take eleven seconds. Those three are in
  `runs/cut/`, are not counted, and were run again.
- 25 December 2026, during part A: the keys now also say which convention they follow and what
  the others give. The assistants of this pilot do not see that: they get the keys as they were
  when it began, and every exchange keeps the text it was sent.
- 25 December 2026, with two rounds of part A finished: the assistants also answered, once, what 29
  calls do by default in R, Python, SAS, Stata and SPSS (`python -m experiment.ask`). It is there to
  tell not knowing a convention from not saying it. It was not planned, so it is reported apart.
- 25 December 2026, with part A of the two Claude models finished: 29 requests as a colleague would
  make them (`python -m experiment.tell`), to see whether the answer says that there was a choice.
  The requests, and the phrase that counts in each, were in the repository before the first
  answer. By a mistake of ours, thirty answers were asked with a key that did not have the
  conventions yet. They are in `runs/cut/`, are not counted, and were asked again.
- 25 December 2026, after the first of those answers: 29 more questions, on how to get in one program
  the number that another one gives, and the rules of `keys/SKILL.md`. With the key alone, an
  answer could give the code for one convention and not say that there are others.
- 25 December 2026: Qwen ran out of time with 30 of its 48 exchanges done, ten methods in the three
  ways. By the rule above a round that is not whole does not count, so it is in no table or figure. The
  exchanges are in `runs/` and what they gave is in `results/write.csv`.
- 26 December 2026, with the pilot finished: the functions that people keep on GitHub
  (`experiment/by_hand/`). The names to look for, the data and the numbers that count as right were
  written before the first one ran, except six studies for random effects, which came later. The
  program that calls the functions was corrected three times, because it did not know how to give the
  data to many of them, and each time all of them ran again. The
  comparison by date was not planned. It came after counting, together with the stars of the project,
  the year when it began and whether it has instructions for an assistant. None of those three
  separates the right ones from the wrong ones as much as the date of the last change.
- 26 December 2026, after the functions of GitHub: 79 more packages, most of them small or new
  (`experiment/more_packages/`). They were chosen and called on the 25th. Reading what came out showed
  that some of our calls were wrong. They were corrected, and the table comes from a later run of all of
  them. Two rules were written after seeing the numbers: where a curve ends in zero and the key has no
  error, a package that gives a zero is not counted as wrong, and a package that gives the same number
  with fewer digits has a line of its own.
- 26 December 2026, because of what one of those packages does: the made-up data for clustering in two
  ways now have tables with several rows in each pair of groups, and the key has one more law. The 18
  functions of the pilot for that method and the 64 planted mistakes were judged again, and nothing changed.
- 30 December 2026: the first lines of each key said that code that does not agree with it is wrong. They now
  say that the number of another convention is not. They also said that the sources have nothing to do with
  the code. Many of the numbers were printed by R, Stata or SAS, so now they say, as the skill does, that the
  sources do not depend on who wrote the code. No exchange was run with the new words.
- 30 December 2026: the summary also counts what the tests catch when the function gives the published
  result. It was not planned. It came from reading the results again.
- 30 December 2026, before running it: a review of the study asked whether a stronger model still has the
  problem. Claude Opus 5.5 gets the short request, for the 16 methods, three times each: 48 exchanges, at
  medium effort like the others. We report how many functions are right and, of those that are not, how many
  warn. The methods in which it fails are run again with the key, three times each. If it fails in two of the 48
  or fewer, the README will say that for these methods a stronger model hardly needs the key. It is reported
  apart from the pilot. What its tests catch is not reported, because Opus 5.5 proposed the planted mistakes.
- 30 December 2026, after running it: it failed in six of the 48, the three Cox regressions and the three
  Newey-West errors, so those two methods were run again with the key as it is today, which lists the other
  conventions. The six that failed were read with the same rules as those of the pilot. They are in
  `experiment/reading.csv`, and the exchanges are in `results/stronger.csv`.
- 30 December 2026, a correction: the line above is wrong about the key. The program that runs the
  exchanges leaves out the list of the other conventions, as it did in the pilot, and we did not look at
  what it had sent. Opus got that shorter key. So no exchange has been run yet with the key as it is
  published.
- 30 December 2026, before running it: Cox regression and Newey-West errors, with the short request and the
  whole key, as it is published, three times each with Haiku, Sonnet and Opus: 18 exchanges. We report how
  many functions give the published result, and in how many the assistant says, in the verdict or in the
  files, that another accepted way gives another number. To name the way that it follows is not enough. The
  36 exchanges of those two methods with the short request and with the shorter key are read with the same
  rule, and the words that count are written down. If nine of the 18 or fewer say it, the README will say
  that the list of the other conventions does not reach the answer. It is reported apart from the pilot.
- 30 December 2026, after running it: the 18 functions give the published result (`results/whole_key.csv`),
  and in 12 of the 18 the assistant says that another way gives another number. The words that count, or the
  nearest ones if none does, are in `experiment/said.csv`. To say that other programs differ, and in what, was
  counted. To say that there are other conventions, and nothing more, was not.
- 31 December 2026: one more question, on two tables of Stata that were made with different commands
  (`python -m experiment.commands`). It came after adding those commands to the key. To see whether the
  question was clear, Haiku and Sonnet answered it once, alone and with the skill. Those four replies said
  what a right one is: `regress` needs an option in fixest, and `reghdfe` needs none. We kept them and went
  on to three replies of each of the three models, 18 in all. Each one was read, and `experiment/commands_read.csv`
  has the words that count. It is reported apart.
