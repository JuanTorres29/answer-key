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

KEYS = pathlib.Path(__file__).resolve().parent.parent / "keys"

HEADER = """# Answer key: {title}

What is known about this method from sources that have nothing to do with the code under
test. If the code and this key disagree, the code is wrong until someone shows otherwise.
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


def conventions(name):
    """Which convention the key follows and what the others give, in Markdown."""
    text = f"\n## Where right answers part\n\nWhat this key follows. {FOLLOWS[name]}\n\n"
    text += "Others are accepted too, and give other numbers. Say which one you follow.\n\n"
    for number, other in enumerate(CONVENTIONS[name], 1):
        gives = _changes(other, ENTRIES[name].examples[other.example])
        text += f"{number}. **{other.name}.** {other.who} "
        text += f"On example {other.example + 1} it gives {gives}.\n"
    return text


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
same gives on the same data. [questions.csv](questions.csv) asks about the same facts one by one, to
test an assistant that answers instead of writing code.

| Method | Output | Published | Another way gives | What the other way does |
| --- | --- | ---: | ---: | --- |
"""
    for name, entry in ENTRIES.items():
        for number, other in enumerate(CONVENTIONS[name]):
            output, published, gives = _first_change(other, entry.examples[other.example])
            title = f"[{entry.title}]({name}/ANSWER_KEY.md)" if number == 0 else ""
            text += f"| {title} | {output} | {published} | {gives} | {other.name} |\n"
    return text


def main(arguments):
    (KEYS / "README.md").write_text(index(), encoding="utf-8", newline="\n")
    for name, entry in ENTRIES.items():
        folder = KEYS / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "ANSWER_KEY.md").write_text(key(entry, name), encoding="utf-8", newline="\n")
        if "--data" in arguments:
            for file in tables_of(entry):
                (folder / file).write_text(table(file), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1:])
