"""Runs the exchanges of the study and keeps every word of them in `runs/`.

    python -m experiment.run write --assistants haiku sonnet --repeats 3
    python -m experiment.run check --assistants haiku sonnet

In part `write` the assistant gets the short description of the function, the full one, or
the short one with the answer key. In part `check` it gets a whole function, with a planted
mistake or without one, alone or with the answer key.

That `key` is the first version, without the list of the other conventions. The one that is
published has it, and came after the pilot: `write --conditions whole`.

What is already in `runs/` is not repeated, so a run that was cut goes on where it stopped.
"""

import argparse
import concurrent.futures
import json
import pathlib
import time

from bank import render
from bank.entries import ENTRIES

from . import assistants, exchange, plant, short

RUNS = pathlib.Path(__file__).resolve().parent.parent / "runs"
CONDITIONS = {"write": ("short", "full", "key"), "check": ("plain", "key")}


def jobs(part, names, conditions, repeats, methods):
    """In an order that keeps the comparison balanced if the run is cut."""
    numbers = range(1, repeats + 1) if part == "write" else range(plant.PER_METHOD + 1)
    return [
        (part, assistant, condition, method, number)
        for number in numbers for method in methods for assistant in names
        for condition in conditions
    ]


def where(part, assistant, condition, method, number):
    return RUNS / part / assistant / condition / f"{method}.{number}.json"


def one(job):
    part, assistant, condition, method, number = job
    entry = ENTRIES[method]
    if part == "check":
        code = plant.versions(method)[number]
    elif condition == "full":
        code = exchange.description(plant.source(method))
    else:
        code = short.DESCRIPTIONS[method]
    key, tables = None, {}
    if condition in ("key", "whole"):
        key = render.key(entry, method if condition == "whole" else None)
        tables = {name: render.table(name) for name in render.tables_of(entry)}
    start = time.time()
    for attempt in range(3):
        try:
            result = exchange.exchange(
                lambda text: assistants.ask(assistant, text), part, code, key, tables
            )
            break
        except assistants.NoReply as error:
            if attempt == 2:
                return f"NO REPLY {'/'.join(map(str, job))}: {error}"
            time.sleep(20)
    result = {
        "part": part, "assistant": assistant, "model": assistants.ASSISTANTS[assistant],
        "condition": condition, "method": method, "number": number,
        "when": time.strftime("%Y-%m-%d %H:%M", time.gmtime(start)), **result,
    }
    path = where(*job)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(result, indent=1, ensure_ascii=False)
    here = json.dumps(str(RUNS.parent), ensure_ascii=False)[1:-1]    # the folder of whoever runs it
    path.write_text(text.replace(here, "PROJECT"), encoding="utf-8")
    return (
        f"{'/'.join(map(str, job)):50} {result['verdict']:7} "
        f"{'passes' if result['passed'] else 'FAILS'} in {len(result['turns'])} turns, "
        f"{time.time() - start:.0f} s {assistants.used or ''}"
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("part", choices=CONDITIONS)
    parser.add_argument("--assistants", nargs="+", default=["haiku", "sonnet"])
    parser.add_argument("--conditions", nargs="+")
    parser.add_argument("--methods", nargs="+", default=list(ENTRIES))
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--at-once", type=int, default=4)
    options = parser.parse_args()

    conditions = options.conditions or CONDITIONS[options.part]
    todo = jobs(options.part, options.assistants, conditions, options.repeats, options.methods)
    todo = [job for job in todo if not where(*job).exists()]
    print(f"{len(todo)} exchanges to go", flush=True)
    with concurrent.futures.ThreadPoolExecutor(options.at_once) as pool:
        for line in pool.map(one, todo):
            print(line, flush=True)


if __name__ == "__main__":
    main()
