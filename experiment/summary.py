"""Counts what `score.py` found and draws the figure of the pilot.

    python -m experiment.summary

    results/summary.csv    one row per assistant and condition, parts A and B
    results/checking.csv   one row per assistant and condition, part C
    figures/pilot.svg

`experiment/reading.csv` is not computed: every function that is not right was read, to say
whether it is a mistake or another accepted convention, and what the answer said about it:

    warns     that other programs give other numbers, or that this result has to be confirmed
              even if its tests pass
    names     the convention that it follows, and not that there are others
    nothing
"""

import csv
import pathlib

import pandas as pd

from bank.entries import ENTRIES

from .plant import PER_METHOD

HERE = pathlib.Path(__file__).resolve().parent
RESULTS, FIGURES = HERE.parent / "results", HERE.parent / "figures"
ASSISTANTS = {"haiku": "Claude Haiku 5.5", "sonnet": "Claude Sonnet 5.5", "qwen": "Qwen 3.5, 9B"}
WRITE = {"short": "Short request", "full": "Full description", "key": "Short request and key"}
CHECK = {"plain": "The function alone", "key": "With the key"}
ONE = ["assistant", "condition", "method", "repeat"]


def whole(runs, by, size):
    """The exchanges of the rounds that were finished: an unfinished round does not count."""
    return runs[runs.groupby(by).method.transform("size") == size]


def writing():
    """One row per assistant and condition: the functions, and what their tests catch."""
    runs = whole(
        pd.read_csv(RESULTS / "write.csv"), ["assistant", "repeat"], len(WRITE) * len(ENTRIES)
    )
    read = pd.read_csv(HERE / "reading.csv") if (HERE / "reading.csv").exists() else None
    if read is not None:
        runs = runs.merge(read, on=ONE, how="left", validate="one_to_one")
        unread = runs[(runs.right == 0) & runs.kind.isna()]
        assert unread.empty, f"not read yet:\n{unread[ONE].to_string(index=False)}"
        assert not (runs.right == 1)[runs.kind.notna()].any(), "a right function was read as wrong"
    catches = [name for name in runs if name.startswith("catches_")]
    rows = []
    for assistant in ASSISTANTS:
        for condition in WRITE:
            mine = runs[(runs.assistant == assistant) & (runs.condition == condition)]
            if mine.empty:
                continue
            right, wrong = mine[mine.right == 1], mine[mine.right == 0]
            row = {
                "assistant": assistant, "condition": condition, "functions": len(mine),
                "right": int(mine.right.sum()), "not_right": len(wrong),
                "silent": int(wrong.silent.sum()),
                "mistakes_tried": len(mine) * len(catches),
                "mistakes_caught": int(mine[catches].to_numpy().sum()),
                "tried_when_right": len(right) * len(catches),
                "caught_when_right": int(right[catches].to_numpy().sum()),
            }
            if read is not None:
                for kind in ("convention", "mistake"):
                    row[kind] = int((wrong.kind == kind).sum())
                for said in ("warns", "names", "nothing"):
                    row[said] = int((wrong.said == said).sum())
            rows.append(row)
    return pd.DataFrame(rows)


def checking():
    """One row per assistant and condition: planted mistakes found and false alarms."""
    runs = whole(
        pd.read_csv(RESULTS / "check.csv"), ["assistant"],
        len(CHECK) * len(ENTRIES) * (1 + PER_METHOD),
    )
    planted, clean = runs[runs.mistake > 0], runs[runs.mistake == 0]
    rows = []
    for assistant in ASSISTANTS:
        for condition in CHECK:
            of = lambda t: t[(t.assistant == assistant) & (t.condition == condition)]
            if len(of(planted)):
                rows.append({
                    "assistant": assistant, "condition": condition,
                    "mistakes": len(of(planted)), "found": int(of(planted).called_wrong.sum()),
                    "right_functions": len(of(clean)),
                    "false_alarms": int(of(clean).called_wrong.sum()),
                })
    return pd.DataFrame(rows)


# ----- the figure ---------------------------------------------------------------------------

RIGHT, SAID, SILENT, CAUGHT = "#1b5fa8", "#b4bfca", "#d9822b", "#56657a"
INK, SOFT, GRID = "#14181d", "#4b5560", "#dde3e7"
WIDTH, LABELS, BAR, PITCH, SPLIT = 700, 148, 13, 20, 452
FONT = "IBM Plex Sans, Segoe UI, Helvetica, Arial, sans-serif"


def _text(x, y, words, color=INK, size=10.5, anchor="start", weight=400):
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" fill="{color}" font-size="{size}" '
        f'text-anchor="{anchor}" font-weight="{weight}">{words}</text>'
    )


def _bar(x, y, wide, color, last):
    """A bar whose far end is rounded only when nothing follows it."""
    if wide <= 0:
        return ""
    r = min(3, wide / 2) if last else 0
    return (
        f'<path d="M{x:.1f},{y}h{wide - r:.1f}a{r},{r} 0 0 1 {r},{r}v{BAR - 2 * r}'
        f'a{r},{r} 0 0 1 -{r},{r}h-{wide - r:.1f}z" fill="{color}"/>'
    )


def figure(table, bank):
    out, top = [], 16
    y = top
    out.append(_text(LABELS, 11, "The function it wrote", weight=600, size=11.5))
    out.append(_text(SPLIT + 24, 11, "Planted mistakes its tests catch", weight=600, size=11.5))
    wide_a, wide_b = SPLIT - LABELS - 20, WIDTH - SPLIT - 24
    for assistant, name in ASSISTANTS.items():
        mine = table[table.assistant == assistant]
        if mine.empty:
            continue
        y += 13
        out.append(_text(0, y, name, weight=600))
        y += 6
        for row in mine.itertuples():
            out.append(_text(0, y + 10, WRITE[row.condition], SOFT))
            parts = [(row.right, RIGHT), (row.not_right - row.silent, SAID), (row.silent, SILENT)]
            full = [p for p in parts if p[0]]
            x, unit = LABELS, (wide_a - 2 * (len(full) - 1)) / row.functions
            for i, (count, color) in enumerate(full):
                out.append(_bar(x, y, count * unit, color, i == len(full) - 1))
                ink = "#fff" if color == RIGHT else INK
                if count * unit > 15:
                    out.append(_text(x + count * unit / 2, y + 10, count, ink, 9.6, "middle", 600))
                x += count * unit + 2
            share = row.mistakes_caught / row.mistakes_tried
            end = SPLIT + 24 + share * wide_b
            out.append(_bar(SPLIT + 24, y, share * wide_b, CAUGHT, True))
            out.append(_text(end - 7, y + 10, f"{share:.0%}", "#fff", 9.6, "end", 600))
            y += PITCH
        y += 3
    at = SPLIT + 24 + bank * wide_b
    out.insert(0, f'<line x1="{at:.1f}" x2="{at:.1f}" y1="{top + 2}" y2="{y}" stroke="{INK}" stroke-dasharray="2 3"/>')
    out.append(_text(at, y + 12, f"The key itself: {bank:.0%}", INK, 9.8, "end"))
    x, y = LABELS, y + 12
    legend = [(RIGHT, "The accepted result"), (SAID, "Another, not sure or tests failing"),
              (SILENT, "Another, called right")]
    for color, words in legend:
        out.append(f'<circle cx="{x + 4}" cy="{y - 3.6}" r="4" fill="{color}"/>')
        out.append(_text(x + 12, y, words, SOFT, 9.4))
        x += 22 + 4.6 * len(words)
    height = y + 8
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" '
        f'font-family="{FONT}" role="img" aria-label="Functions written by each assistant that give '
        f'the accepted result, and share of planted mistakes that its tests catch">',
        f'<rect width="{WIDTH}" height="{height}" fill="#fff"/>', *out, "</svg>", "",
    ])


def bank_share():
    rows = csv.DictReader(open(RESULTS / "bank.csv", encoding="utf-8"))
    rows = [row for row in rows if row["mistake"] != "0"]
    return sum(int(r["examples"]) or int(r["laws"]) for r in rows) / len(rows)


if __name__ == "__main__":
    table = writing()
    table.to_csv(RESULTS / "summary.csv", index=False, lineterminator="\n")
    print(table.to_string(index=False))
    FIGURES.mkdir(exist_ok=True)
    (FIGURES / "pilot.svg").write_text(figure(table, bank_share()), encoding="utf-8", newline="\n")
    if (RESULTS / "check.csv").exists():
        check = checking()
        check.to_csv(RESULTS / "checking.csv", index=False, lineterminator="\n")
        print(check.to_string(index=False))
