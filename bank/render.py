"""Writes the answer key of a method as files that a person or an assistant can read.

    python -m bank.render            keys/<method>/ANSWER_KEY.md, for every method
    python -m bank.render --data     also the tables behind the larger examples (not kept
                                     in the repository: they belong to their authors)
"""

import csv
import io
import pathlib
import sys

import numpy as np

from . import data
from .check import call, printed
from .conventions import CONVENTIONS, FOLLOWS
from .entries import ENTRIES
from .options import IN_STATA_18, STATA_18, WARNINGS
from .options import rows as options

KEYS = pathlib.Path(__file__).resolve().parent.parent / "keys"

HEADER = """# Answer key: {title}

What is known about this method from sources that do not depend on who wrote the code under
test. If on these examples the code gives a number that is not here, it is wrong until someone
shows otherwise. The number of another convention is not wrong, but say which one it follows.
"""


def _by_type():
    score, kind, _ = data.api_strata()
    return ["school_type", "score"], zip(kind, score.astype(int))


def _by_district():
    score, district, _ = data.api_clusters()
    return ["district", "score"], zip(district, score.astype(int))


def _by_district_and_type():
    score, district, kind, _, _ = data.api_post_strata()
    students = data.api_post_strata("students")[0]
    rows = zip(district, kind, score.astype(int), students.astype(int))
    return ["district", "school_type", "score", "students"], rows


def _petersen():
    rows = data.petersen()
    return ["firm", "year", "x", "y"], ([int(a), int(b), c, d] for a, b, c, d in rows)


def _idle():
    return ["period", "usr", "idle"], ([i + 1, a, b] for i, (a, b) in enumerate(data.idle2()))


TABLES = {
    "schools_by_type.csv": _by_type,
    "schools_by_district.csv": _by_district,
    "schools_by_district_and_type.csv": _by_district_and_type,
    "petersen.csv": _petersen,
    "idle2.csv": _idle,
}


def table(name):
    """The text of one of the larger data sets, as CSV."""
    header, rows = TABLES[name]()
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(header)
    writer.writerows([getattr(v, "item", lambda v=v: v)() for v in row] for row in rows)
    return out.getvalue()


def tables_of(entry):
    return sorted({example.table for example in entry.examples if example.table})


def _label(output):
    return output if " " in output or "`" in output else f"`{output}`"


def _changes(convention, example):
    """What a convention gives on a published example, where it is not what was published."""
    got = call(convention.function, example.arguments())
    got = example.pick(got) if example.pick else got
    parts = []
    for name, texts in example.published.items():
        if name not in got:
            continue
        values = np.ravel(np.asarray(got[name], float))
        close = [printed(t) for t in ([texts] if isinstance(texts, str) else texts)]
        if any(abs(v - number) > slack for v, (number, slack) in zip(values, close)):
            parts.append(f"{_label(name)} {', '.join(f'{v:.7g}' for v in values)}")
    return "; ".join(parts)


def listed(words):
    return " and ".join([", ".join(words[:-1]), words[-1]] if len(words) > 1 else words)


def programs(name):
    """What each program follows as it is, and what to add to follow another convention."""
    label = {None: "This key"} | {
        i: str(i + 1) for i, other in enumerate(CONVENTIONS[name]) if not other.apart
    }
    calls = {}
    for row in options():
        if row["method"] == name:
            calls.setdefault((row["program"], row["language"], row["call"]), []).append(row)
    if not calls:
        return ""
    ran = [one for one in ("R", "Python") if any(one == language for _, language, _ in calls)]
    read = [program for program, language, _ in calls if program == language]
    added = [program for program, language, _ in calls if language not in (program, *ran)]
    text = "\n### What to write in each program\n\n"
    text += f"We ran the calls of {listed(ran)} on the published examples."
    if read:
        text += f" What is said of {listed(read)} comes from the manual."
    if added:
        text += f" What is said of {listed(added)} comes from what their authors publish."
    if name in IN_STATA_18:
        ran = listed([f"`{command}`" for command in IN_STATA_18[name]])
        text += f" For {ran} we also compared it with [what Stata 18 gave]({STATA_18}) on other "
        text += "data."
    text += "\n\n| Program | As it is | Follows | To follow another |\n| --- | --- | --- | --- |\n"
    for (program, language, code), (plain, *more) in calls.items():
        where = program if program == language else f"{language}, {program}"
        others = [f"{label[row['place']]}: `{row['add']}`" for row in more]
        known = {row["place"] for row in (plain, *more)}
        if missing := [label[place] for place in label if place not in known]:
            others.append(f"{listed(missing)}: no option")
        text += f"| {where} | `{code}` | {label[plain['place']]} | {'. '.join(others)} |\n"
    return text + (f"\n{WARNINGS[name]}\n" if name in WARNINGS else "")


def conventions(name):
    """Which convention the key follows and what the others give, in Markdown."""
    text = f"\n## Where right answers part\n\nWhat this key follows. {FOLLOWS[name]}\n\n"
    text += "Others are accepted too, and give other numbers. Say which one you follow, and tell "
    text += "whoever uses the result that there are others.\n\n"
    for number, other in enumerate(CONVENTIONS[name], 1):
        gives = _changes(other, ENTRIES[name].examples[other.example])
        text += f"{number}. **{other.name}.** {other.who} "
        text += f"On example {other.example + 1} it gives {gives}.\n"
    warning = f"\n{WARNINGS[name]}\n" if name in WARNINGS else ""
    return text + (programs(name) or warning)


def key(entry, name=None):
    """The answer key of one method, in Markdown; with its conventions if it gets the name."""
    text = HEADER.format(title=entry.title)
    for number, example in enumerate(entry.examples, 1):
        text += f"\n## Published example {number}: {example.name}\n\n{example.data}\n"
        if example.table:
            columns = ", ".join(TABLES[example.table]()[0])
            text += f"The data are in `{example.table}`, with columns {columns}.\n"
        text += "\n| Output | Published value |\n| --- | --- |\n"
        for output, value in example.published.items():
            label = _label(output)
            text += f"| {label} | {value if isinstance(value, str) else ', '.join(value)} |\n"
        text += f"\nSource: {example.source}\n"
    text += conventions(name) if name else ""
    text += "\n## Laws: true for any data\n\n"
    text += "".join(f"{i}. {law.text}\n" for i, law in enumerate(entry.laws, 1))
    return text


def _first_change(convention, example):
    """The first published number that a convention changes: its name, the number, the other."""
    got = call(convention.function, example.arguments())
    got = example.pick(got) if example.pick else got
    for name, texts in example.published.items():
        texts = [texts] if isinstance(texts, str) else texts
        for text, value in zip(texts, np.ravel(np.asarray(got.get(name, []), float))):
            number, slack = printed(text)
            if abs(value - number) > slack:
                other = f"{value:.4g}" if abs(value) < 1000 else f"{value:.0f}"
                return _label(name), text, other
    raise ValueError(f"{convention.name} changes nothing")


def index():
    """The list of the keys, with a number that changes from one accepted way to another."""
    text = """# The keys

One per method. The table shows a published number and what another accepted way of doing the
same gives on the same data. [options.csv](options.csv) says what to write in each program to follow
each way. Two lists test an assistant that answers instead of writing code:
[questions.csv](questions.csv) asks about the same facts one by one, and [choices.csv](choices.csv)
has requests in which a good answer says that there was a choice.

| Method | Output | Published | Another way gives | What the other way does |
| --- | --- | ---: | ---: | --- |
"""
    for name, entry in ENTRIES.items():
        for number, other in enumerate(CONVENTIONS[name]):
            output, published, gives = _first_change(other, entry.examples[other.example])
            title = f"[{entry.title}]({name}/ANSWER_KEY.md)" if number == 0 else ""
            text += f"| {title} | {output} | {published} | {gives} | {other.name} |\n"
    return text


SKILL = """# How to use an answer key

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
"""


def skill():
    """The keys as a skill for an assistant: the rules above and where each key is."""
    titles = "; ".join(entry.title for entry in ENTRIES.values())
    text = f"""---
name: answer-key
description: "Published numbers, conventions and laws for {len(ENTRIES)} statistical methods. Use it when you write, run, test or review code for one of these, or when two programs do not give the same number. {titles}."
---

{SKILL}
| Method | Key |
| --- | --- |
"""
    return text + "".join(
        f"| {entry.title} | [{name}/ANSWER_KEY.md]({name}/ANSWER_KEY.md) |\n"
        for name, entry in ENTRIES.items()
    )


def main(arguments):
    (KEYS / "README.md").write_text(index(), encoding="utf-8", newline="\n")
    (KEYS / "SKILL.md").write_text(skill(), encoding="utf-8", newline="\n")
    for name, entry in ENTRIES.items():
        folder = KEYS / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "ANSWER_KEY.md").write_text(key(entry, name), encoding="utf-8", newline="\n")
        if "--data" in arguments:
            for file in tables_of(entry):
                (folder / file).write_text(table(file), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1:])
