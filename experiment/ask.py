"""Asks the assistants what each program does by default: the questions of keys/questions.csv.

    python -m experiment.ask --assistants haiku sonnet qwen

This part is not in the protocol. It came later, to tell not knowing a convention from not
saying it. Every answer is kept in `runs/ask/`, and what is there is not asked again. The table
is results/defaults.csv: an answer is right if it has the line that was asked for.
"""

import argparse
import concurrent.futures
import csv
import json
import time

from bank.questions import questions

from . import assistants
from .run import RUNS

RESULTS = RUNS.parent / "results" / "defaults.csv"


def one(job):
    assistant, row = job
    path = RUNS / "ask" / assistant / f"{row['id']}.json"
    if not path.exists():
        try:
            reply, took = assistants.ask(assistant, row["input"])
        except assistants.NoReply as error:
            print(f"NO REPLY {assistant} {row['id']}: {error}", flush=True)
            return None
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            "assistant": assistant, "model": assistants.ASSISTANTS[assistant],
            "when": time.strftime("%Y-%m-%d %H:%M", time.gmtime()), "id": row["id"],
            "input": row["input"], "reply": reply, **took,
        }, indent=1, ensure_ascii=False), encoding="utf-8")
    kept = json.loads(path.read_text(encoding="utf-8"))
    assert kept["input"] == row["input"], f"{path} answers another question"
    right = int(row["target"].lower() in kept["reply"].lower())
    last = kept["reply"].strip().splitlines()[-1] if kept["reply"].strip() else ""
    print(f"{assistant:7} {row['id']} {right} {row['target']} | {last[:80]}", flush=True)
    return {
        "assistant": assistant, "id": row["id"], "method": row["method"], "right": right,
        "target": row["target"], "answer": last,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--assistants", nargs="+", default=list(assistants.ASSISTANTS))
    parser.add_argument("--at-once", type=int, default=1)
    options = parser.parse_args()

    asked = [row for row in questions() if row["kind"] == "default"]
    jobs = [(name, row) for name in options.assistants for row in asked]
    with concurrent.futures.ThreadPoolExecutor(options.at_once) as pool:
        rows = [row for row in pool.map(one, jobs) if row]
    with open(RESULTS, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for name in options.assistants:
        mine = [row["right"] for row in rows if row["assistant"] == name]
        print(f"{name}: {sum(mine)} right of {len(mine)}")


if __name__ == "__main__":
    main()
