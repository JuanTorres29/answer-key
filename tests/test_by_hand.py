"""What the README says about the functions of GitHub is what the table has."""

import pathlib

from experiment.by_hand.table import NAMES, count

README = pathlib.Path(__file__).resolve().parent.parent / "README.md"


def test_readme_says_what_the_table_has():
    c, text = count(), README.read_text(encoding="utf-8")
    text = " ".join(text.split())
    three = ("benjamini_hochberg", "icc_agreement", "kaplan_meier")
    for method in three:
        new, old = c[method, "2026"], c[method, "before"]
        row = [line for line in text.split(" | | ") if line.startswith(NAMES[method])]
        assert f"{new[0]} " in row[0] and f" of {new[1]} | {old[0]} " in row[0]
        assert f" of {old[1]}" in row[0]
    rest = [
        [sum(c[m, year][k] for m in NAMES if m not in three) for k in (0, 1)]
        for year in ("2026", "before")
    ]
    assert f"The other five | {rest[0][0]} of {rest[0][1]} | {rest[1][0]} of {rest[1][1]} " in text
    (k, n), (l, m) = c["", "2026"], c["", "before"]
    assert f"All | {k} of {n:,} ({100 * k / n:.1f}%) | {l} of {m} ({100 * l / m:.0f}%)" in text
    assert (
        f"There are {c['ran']:,} in that count, with the {c['', ''][1]} that have no date" in text
    )
    assert f"Another {c['results']['something else']} turned out to be something else" in text
    assert f"could not call {c['results']['not called']}," in text
    assert f"The other {c['all']:,} do it by hand" in text


def test_the_usual_mistake():
    c, text = count(), " ".join(README.read_text(encoding="utf-8").split())
    order = (
        "adjusted p-values without the step that keeps the order",
        "keeps the order from the wrong end (a running maximum)",
    )
    many = sum(c["mistakes"]["benjamini_hochberg", what] for what in order)
    assert (
        f"Of the {c['benjamini_hochberg'][0]} wrong ones of Benjamini-Hochberg, {many} leave out the step"
        in text
    )


def test_corrections_for_clusters():
    c, text = count(), " ".join(README.read_text(encoding="utf-8").split())
    kinds = c["corrections"]
    simple = sum(n for k, n in kinds.items() if k.endswith(" G/(G-1)") or k == "G/(G-1)")
    none = kinds["CR0"] + kinds["of the mean, CR0"] + kinds["of the mean, Miller"]
    assert f"Of {sum(kinds.values())} for clustered errors, {kinds['Stata']} correct" in text
    assert f"{simple} in a simpler way, and {none} do not correct" in text
    assert f"In {c['silent']}, no name, comment or docstring says which one it is" in text
