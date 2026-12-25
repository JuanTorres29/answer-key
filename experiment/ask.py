"""Asks the assistants about the programs: the questions of keys/questions.csv that are not numbers.

    python -m experiment.ask --assistants haiku sonnet qwen

`default` asks what a call does when nobody tells it otherwise, and `match` what to add to it to
get the numbers of another program. The assistant gets each question in three ways:

    alone    the question
    key      and the answer key of the method
    skill    and the rules of keys/SKILL.md, before the key

It is right if what it writes after the last "ANSWER:" is the answer. Every reply is kept in
`runs/ask/`, and what is there is not asked again. The table is results/asked.csv. This part was
not planned: it came after part A, to tell not knowing a convention from not saying it.
"""

import argparse
import concurrent.futures
import csv
import json
import re
import time

from bank import render
from bank.entries import ENTRIES
from bank.questions import questions

from . import assistants
from .run import RUNS

RESULTS = RUNS.parent / "results" / "asked.csv"
KINDS = ("default", "match")
KEY = """
This is what is known about the method:

~~~markdown
{key}
~~~
"""
CONDITIONS = ("alone", "key", "skill")


def given(row, condition):
    """What the assistant is sent: the question, and after it the key, or the rules and the key."""
    if condition not in ("key", "skill"):
        return row["input"]
    rules = f"\n{render.SKILL}" if condition == "skill" else ""
    known = KEY.format(key=render.key(ENTRIES[row["method"]], row["method"]))
    return row["input"] + "\n" + rules + known


def replied(part, assistant, condition, row, text):
    """The reply to a text. It is asked once, and from then on it is read from `runs/`."""
    path = RUNS / part / assistant / condition / f"{row['id']}.json"
    if not path.exists():
        try:
            reply, took = assistants.ask(assistant, text)
        except assistants.NoReply as error:
            print(f"NO REPLY {assistant} {condition} {row['id']}: {error}", flush=True)
            return None
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            "assistant": assistant, "model": assistants.ASSISTANTS[assistant],
            "condition": condition, "when": time.strftime("%Y-%m-%d %H:%M", time.gmtime()),
            "id": row["id"], "input": text, "reply": reply, **took,
        }, indent=1, ensure_ascii=False), encoding="utf-8")
    kept = json.loads(path.read_text(encoding="utf-8"))
    assert kept["input"] == text, f"{path} answers another question"
    return kept["reply"]


def answered(reply):
    """What comes after the last ANSWER: of a reply, without the marks of Markdown."""
    found = re.findall(r"ANSWER:[ \t]*(.*)", re.sub(r"[*`]", "", reply), re.IGNORECASE)
    return found[-1].strip() if found else ""


def is_right(reply, target):
    answer = target.removeprefix("ANSWER: ")
    return re.match(re.escape(answer) + r"(?![\w-])", answered(reply), re.IGNORECASE) is not None


def one(job):
    assistant, condition, row = job
    reply = replied("ask", assistant, condition, row, given(row, condition))
    if reply is None:
        return None
    right, last = int(is_right(reply, row["target"])), answered(reply)
    print(f"{assistant:7} {condition:6} {row['id']} {right} {row['target']} | {last[:60]}", flush=True)
    return {
        "assistant": assistant, "condition": condition, "kind": row["kind"], "id": row["id"],
        "method": row["method"], "right": right, "target": row["target"], "answer": last,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--assistants", nargs="+", default=list(assistants.ASSISTANTS))
    parser.add_argument("--conditions", nargs="+", default=CONDITIONS, choices=CONDITIONS)
    parser.add_argument("--kinds", nargs="+", default=KINDS, choices=KINDS)
    parser.add_argument("--at-once", type=int, default=1)
    options = parser.parse_args()

    jobs = [
        (name, condition, row) for row in questions() if row["kind"] in options.kinds
        for name in options.assistants for condition in options.conditions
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
            for kind in options.kinds:
                right = [
                    r["right"] for r in rows
                    if (r["assistant"], r["condition"], r["kind"]) == (name, condition, kind)
                ]
                print(f"{name}, {condition}, {kind}: {sum(right)} right of {len(right)}")


if __name__ == "__main__":
    main()
