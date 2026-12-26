"""The table of the functions written by hand, and what the README says about it.

    python -m experiment.by_hand.table           # counts results/by_hand.csv
    python -m experiment.by_hand.table make      # writes it, from the files in .cache/by_hand

The table has one row for each function and no names, because the point is how many and not who:

    result    published number, another accepted way, another ICC than the one it names, wrong,
              something else, or not called
    detail    which convention it follows, or what is wrong with it
    says      for clustered errors: does a name, a comment or a docstring say which correction it is?
    changed   the year in which the file was last changed
    created   the year of the repository

What the judge could not sort by itself was read, and `reading.json` has what was decided.
"""

import collections
import csv
import json
import math
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
WORK, TABLE = ROOT / ".cache" / "by_hand", ROOT / "results" / "by_hand.csv"
COLUMNS = ["method", "result", "detail", "says", "changed", "created"]
NAMES = {
    "benjamini_hochberg": "Benjamini-Hochberg",
    "icc_agreement": "Intraclass correlation",
    "kaplan_meier": "Kaplan-Meier",
    "ols_cluster": "Clustered errors",
    "random_effects": "Random effects",
    "logrank_test": "Log-rank test",
    "mantel_haenszel": "Mantel-Haenszel",
    "mack_chain_ladder": "Chain ladder",
}
RAN = ("published number", "another accepted way", "another ICC than the one it names", "wrong")


def make():
    def get(name):
        return json.loads((WORK / name).read_text(encoding="utf-8"))

    verdicts, reading, dates = get("verdicts.json"), get("reading.json"), get("dates.json")
    rows = []
    for case in {c["id"]: c for c in get("cases.json") if c["id"] in verdicts}.values():
        verdict = verdicts[case["id"]]
        read = reading.get(case["id"][:6], {})
        says = [s["says"] for s in verdict["sets"].values() if s.get("says")]
        if read.get("result"):
            result, detail = read["result"], read.get("detail", "")
        elif verdict["verdict"].startswith("could not"):
            result, detail = "not called", ""
        else:
            result, detail = "published number", ""
        if result == "published number" and says:
            detail = says[0].partition(": ")[2].replace("x alone, ", "")
        when = [dates[w] for w in case["where"] if dates.get(w)]
        first = {
            k: min((d[k][:4] for d in when if d.get(k)), default="") for k in ("changed", "created")
        }
        rows.append(
            [
                case["method"],
                result,
                detail,
                read.get("says", ""),
                first["changed"],
                first["created"],
            ]
        )
    with TABLE.open("w", newline="", encoding="utf-8") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(COLUMNS)
        out.writerows(sorted(rows))


def interval(k, n, z=1.96):
    """Wilson's, for a share."""
    p, d = k / n, 1 + z * z / n
    middle, half = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return 100 * (middle - half) / d, 100 * (middle + half) / d


def count():
    with TABLE.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    ran = [r for r in rows if r["result"] in RAN]
    out = {
        "all": len(rows),
        "ran": len(ran),
        "results": collections.Counter(r["result"] for r in rows),
    }

    def bad(some):
        return sum(r["result"] in RAN[2:] for r in some)

    def when(r):
        return "" if not r["changed"] else "2026" if r["changed"] >= "2026" else "before"

    out["wrong"] = bad(ran)
    for method in ("", *NAMES):
        some = [r for r in ran if method in ("", r["method"])]
        for year in ("2026", "before", ""):
            part = [r for r in some if when(r) == year]
            out[method, year] = (bad(part), len(part))
        out[method] = (bad(some), len(some))
    out["mistakes"] = collections.Counter(
        (r["method"], r["detail"] or r["result"]) for r in ran if r["result"] in RAN[2:]
    )
    right = [r for r in ran if r["method"] == "ols_cluster" and r["result"] == RAN[0]]
    out["corrections"] = collections.Counter(r["detail"] for r in right)
    out["silent"] = sum(r["says"] == "no" for r in right)
    return out


def main():
    c = count()
    print(c["all"], "functions,", c["ran"], "ran and are the method,", c["wrong"], "wrong")
    print(dict(c["results"]), "\n")
    print("| | In a file changed in 2026 | Before | All |\n| --- | ---: | ---: | ---: |")
    for method, name in (*NAMES.items(), ("", "All")):
        cells = [c[method, "2026"], c[method, "before"], c[method]]
        print(f"| {name} | " + " | ".join(f"{k} of {n:,}" for k, n in cells) + " |")
    for year in ("2026", "before"):
        k, n = c["", year]
        low, high = interval(k, n)
        print(f"\n{year}: {100 * k / n:.1f}% ({low:.1f} to {high:.1f})")
    print()
    for (method, what), n in c["mistakes"].most_common():
        print(f"{n:4} {method:20} {what}")
    print("\nThe right ones for clustered errors:", dict(c["corrections"]))
    print("without a word about which:", c["silent"])


if __name__ == "__main__":
    make() if "make" in sys.argv else main()
