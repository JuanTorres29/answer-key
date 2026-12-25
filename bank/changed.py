"""Says if a package gives something else than when the tables in results/ were made.

    python -m bank.packages
    Rscript r/packages.R
    python -m bank.changed

It compares the two tables with those that the repository keeps. A new version is not news; that a
package now agrees with the printed number, or that it no longer does, is.
"""

import csv
import io
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
TABLES = ["results/packages.csv", "results/packages_r.csv"]
NEWS = ["agrees", "output"]


def by_package(text):
    return {(row["method"], row["package"]): row for row in csv.DictReader(io.StringIO(text))}


def changes(before, now):
    """What is new, in words, from the text of a table to that of another."""
    before, now = by_package(before), by_package(now)
    said = []
    for key in sorted(before.keys() | now.keys()):
        old, new = before.get(key), now.get(key)
        if old and new and all(old[name] == new[name] for name in NEWS):
            continue
        said.append(f"{', '.join(key)}: " + " -> ".join(
            f"{row['version']} {'agrees' if row['agrees'] == '1' else 'gives another number'}"
            if row else "not there" for row in (old, new)
        ))
    return said


def main():
    said = []
    for name in TABLES:
        kept = subprocess.run(
            ["git", "show", f"HEAD:{name}"], cwd=ROOT, capture_output=True, check=True
        ).stdout.decode("utf-8")
        said += changes(kept, (ROOT / name).read_text(encoding="utf-8"))
    if said:
        raise SystemExit("\n".join(said))
    print("Every package gives what it gave.")


if __name__ == "__main__":
    main()
