"""Writes the answer key of a method as files that a person or an assistant can read.

    python -m bank.render            keys/<method>/ANSWER_KEY.md, for the twelve methods
    python -m bank.render --data     also the tables behind the larger examples (not kept
                                     in the repository: they belong to their authors)
"""

import csv
import io
import pathlib
import sys

from . import data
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


def key(entry):
    """The answer key of one method, in Markdown."""
    text = HEADER.format(title=entry.title)
    for number, example in enumerate(entry.examples, 1):
        text += f"\n## Published example {number}: {example.name}\n\n{example.data}\n"
        if example.table:
            columns = ", ".join(TABLES[example.table]()[0])
            text += f"The data are in `{example.table}`, with columns {columns}.\n"
        text += "\n| Output | Published value |\n| --- | --- |\n"
        for name, value in example.published.items():
            label = name if " " in name or "`" in name else f"`{name}`"
            text += f"| {label} | {value if isinstance(value, str) else ', '.join(value)} |\n"
        text += f"\nSource: {example.source}\n"
    text += "\n## Laws: true for any data\n\n"
    text += "".join(f"{i}. {law.text}\n" for i, law in enumerate(entry.laws, 1))
    return text


def main(arguments):
    for name, entry in ENTRIES.items():
        folder = KEYS / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "ANSWER_KEY.md").write_text(key(entry), encoding="utf-8", newline="\n")
        if "--data" in arguments:
            for file in tables_of(entry):
                (folder / file).write_text(table(file), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1:])
