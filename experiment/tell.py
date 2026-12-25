"""Does an assistant say that there was a choice? The requests of keys/choices.csv.

    python -m experiment.tell --assistants haiku sonnet

`experiment.ask` asks what a call does by default. Here a colleague asks how to do the same with
the same program. The assistant gets the request in four ways:

    alone    the request
    asked    and one more sentence, that asks for the difference with other programs
    key      and the answer key of the method
    skill    and the rules of keys/SKILL.md, before the key

It has told if the regular expression of the request is found anywhere in the answer. Every
answer is kept in `runs/tell/`, and what is there is not asked again. The table is
results/telling.csv. This part was not planned: it was written, with its rule, before its first
answer, but after part A. The rules of the skill came last, when the first answers with the key
showed that it is not enough to know that there was a choice.
"""

import argparse
import concurrent.futures
import csv
import re

from bank.choices import choices

from . import assistants
from .ask import given, replied
from .run import RUNS

RESULTS = RUNS.parent / "results" / "telling.csv"
ASKED = "Tell me also if other programs would give another number, and why."
CONDITIONS = ("alone", "asked", "key", "skill")


def one(job):
    assistant, condition, row = job
    text = f"{row['input']} {ASKED}" if condition == "asked" else given(row, condition)
    reply = replied("tell", assistant, condition, row, text)
    if reply is None:
        return None
    told = int(re.search(row["target"], reply, re.IGNORECASE) is not None)
    print(f"{assistant:7} {condition:6} {row['id']} {row['program']:16} {told}", flush=True)
    return {
        "assistant": assistant, "condition": condition, "id": row["id"], "method": row["method"],
        "program": row["program"], "told": told,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--assistants", nargs="+", default=list(assistants.ASSISTANTS))
    parser.add_argument("--conditions", nargs="+", default=CONDITIONS, choices=CONDITIONS)
    parser.add_argument("--at-once", type=int, default=1)
    options = parser.parse_args()

    jobs = [
        (name, condition, row) for row in choices() for name in options.assistants
        for condition in options.conditions
    ]
    with concurrent.futures.ThreadPoolExecutor(options.at_once) as pool:
        rows = [row for row in pool.map(one, jobs) if row]
    rows.sort(key=lambda r: (r["assistant"], CONDITIONS.index(r["condition"]), r["id"]))
    with open(RESULTS, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for name in options.assistants:
        for condition in options.conditions:
            told = [r["told"] for r in rows if (r["assistant"], r["condition"]) == (name, condition)]
            print(f"{name}, {condition}: told in {sum(told)} of {len(told)}")


if __name__ == "__main__":
    main()
