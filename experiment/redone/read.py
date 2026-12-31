"""Pair each printed standard error with the one that a system gave.

    python -I experiment/redone/read.py rpwc_repro_material.zip pairs.csv

The file comes from https://zenodo.org/records/22070275 (Kohler, Zollikofer,
Einsiedler, Hoyle and Ash, CC BY 4.0). One row for each coefficient that the
paper prints with a standard error and that the system redid with one.
"""

import csv
import json
import re
import sys
import zipfile

NUMBER = re.compile(r"[-+]?(?:\d[\d,]*\.?\d*|\.\d+)")
COLUMNS = ["paper", "system", "table", "column", "panel", "row",
           "printed", "digits", "redone", "printed_se", "se_digits", "redone_se"]


def number(text):
    """The number of a cell and how many decimals it was printed with."""
    clean = str(text).replace("−", "-").replace("–", "-").replace(" ", "")
    found = NUMBER.search(clean)
    if not found:
        return None, None
    word = found.group().replace(",", "")
    return float(word), len(word.partition(".")[2])


def cells(table):
    """The cells of a table, by where they are."""
    flat = []
    for cell in table.get("cells") or []:
        flat += cell if isinstance(cell, list) else [cell]
    return {(c.get("row_index"), c.get("col_index")): c for c in flat
            if isinstance(c, dict) and c.get("row_index") is not None}


def panels(printed):
    """The panel of each row: how many panel headers come before it."""
    heads = sorted({row for (row, _), c in printed.items()
                    if c.get("row_type") == "panel_header"})
    return lambda row: sum(1 for head in heads if head < row)


def standard_errors(table):
    """Where the standard error of each coefficient is."""
    return {(c["refers_to"], col): (row, col) for (row, col), c in table.items()
            if c.get("row_type") == "se" and c.get("refers_to") is not None}


def runs(archive):
    """Every paper and system: its folder and the printed tables."""
    names = archive.namelist()
    root = names[0].split("/")[0] + "/runs/production/"
    papers = sorted({n[len(root):].split("/")[0] for n in names if n.startswith(root)} - {""})
    for paper in papers:
        folders = {n[len(root):].split("/")[1] for n in names if n.startswith(f"{root}{paper}/")}
        said = json.loads(archive.read(f"{root}{paper}/summaries/{paper}_results.json"))
        for folder in sorted(folders - {"", "summaries"}):
            place = f"{root}{paper}/{folder}/workspace/"
            files = [n for n in names if re.fullmatch(re.escape(place) + r"table_[^/]*\.json", n)]
            yield paper, folder.replace(f"_{paper}_", " "), said, files


def main(source, target):
    kept = 0
    with zipfile.ZipFile(source) as archive, open(target, "w", newline="", encoding="utf-8") as out:
        rows = csv.writer(out, lineterminator="\n")
        rows.writerow(COLUMNS)
        for paper, system, said, files in runs(archive):
            redone = {}
            for name in files:
                try:
                    table = json.loads(archive.read(name))
                except json.JSONDecodeError:
                    continue
                if isinstance(table, dict):
                    redone[str(table.get("table_id"))] = cells(table)
            for table in said["tables"]:
                printed, new = cells(table), redone.get(table["table_id"])
                if not new:
                    continue
                panel, places = panels(printed), standard_errors(printed)
                for (row, col), place in sorted(places.items()):
                    coefficient, error = printed.get((row, col)), printed[place]
                    if not coefficient or coefficient.get("row_type") != "coefficient":
                        continue
                    b, digits = number(coefficient.get("raw_text"))
                    s, se_digits = number(error.get("raw_text"))
                    new_b = new.get((row, col), {}).get("numeric_value")
                    new_s = new.get(place, {}).get("numeric_value")
                    if None in (b, s, new_b, new_s):
                        continue
                    name = " ".join(table["table_id"].split())
                    rows.writerow([paper, system, name, col, panel(row), row,
                                   b, digits, new_b, abs(s), se_digits, new_s])
                    kept += 1
    print(kept, "pairs")


if __name__ == "__main__":
    main(*sys.argv[1:])
