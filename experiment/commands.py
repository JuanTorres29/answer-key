"""Asks how to get in R the errors of two tables of Stata that were made with different commands.

    python -m experiment.commands --assistants haiku sonnet opus --repeats 3

`regress` and `reghdfe` take the same words, `vce(cluster firm year)`, and do not give the same
errors: the key says why. The assistant gets the question alone, or with the rules of keys/SKILL.md
and the key of the method. Every reply is kept in `runs/commands/`, and what is there is not asked
again. It was not planned: it came with the rows of Stata of `bank/options.py`, when the study was
over.

What each reply says was read one by one, in `experiment/commands_read.csv`. For the table of each
command, whether the code leaves fixest as it is (`default`, which is what `reghdfe` does) or asks
for `G.df = "conventional"`, also under its old name (what `regress` does). Then, whether the reply
says that `regress` takes only one variable to cluster by, and the words that show it. The table
is results/commands.csv.
"""

import argparse
import concurrent.futures
import csv

from .ask import given, replied
from .run import RUNS

READ = RUNS.parent / "experiment" / "commands_read.csv"
RESULTS = RUNS.parent / "results" / "commands.csv"
CONDITIONS = ("alone", "skill")
QUESTION = (
    "My do-file has two tables with errors clustered by firm and year. One uses "
    "`regress y x, vce(cluster firm year)` and the other uses "
    "`reghdfe y x, vce(cluster firm year)`. What do I write in R, with fixest, to get the same "
    "standard errors in each one?"
)
RIGHT = {"regress": "conventional", "reghdfe": "default"}


def request(number):
    return {"id": str(number), "method": "ols_two_way_cluster", "input": QUESTION}


def one(job):
    assistant, condition, number = job
    row = request(number)
    reply = replied("commands", assistant, condition, row, given(row, condition))
    print(f"{assistant:7} {condition:6} {number} {len(reply or '')} characters", flush=True)


def table():
    """What was read in each reply, and whether it is right."""
    with open(READ, encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    for row in rows:
        path = RUNS / "commands" / row["assistant"] / row["condition"] / f"{row['repeat']}.json"
        if not path.exists():
            raise SystemExit(f"{path} is not there")
        row["right"] = int(all(row[command] == way for command, way in RIGHT.items()))
    with open(RESULTS, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for condition in CONDITIONS:
        kept = [row for row in rows if row["condition"] == condition]
        print(f"{condition}: {sum(row['right'] for row in kept)} right of {len(kept)}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--assistants", nargs="*", default=[])
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--at-once", type=int, default=2)
    options = parser.parse_args()
    jobs = [
        (assistant, condition, number) for number in range(1, options.repeats + 1)
        for assistant in options.assistants for condition in CONDITIONS
    ]
    with concurrent.futures.ThreadPoolExecutor(options.at_once) as pool:
        list(pool.map(one, jobs))
    if READ.exists():
        table()


if __name__ == "__main__":
    main()
