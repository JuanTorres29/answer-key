"""The columns whose standard errors we can explain, read one by one.

    python -I experiment/redone/explain.py results/redone_pairs.csv results/redone.csv

For each case we read the command of the paper and the code of the system, and
they differ by one factor. Here we divide each standard error of the system by
that factor and look at whether it rounds to the printed one. In the first six
both ways are accepted. In the last one the system entered a column twice.
"""

import csv
import importlib.util
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).parent
spec = importlib.util.spec_from_file_location("one_factor", HERE / "one_factor.py")
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)

CLAUDE, CODEX3 = "claude-opus-4-6 claude-code", "gpt-5.3-codex codex"
CODEX, OPENCODE = "gpt-5.4 codex", "gpt-5.4 opencode"
GLM, GLM_SWE = "z-ai_glm-5 opencode", "z-ai_glm-5 swe-agent"

LOGIT = ("logit, vce(cluster) in Stata: G / (G - 1)",
         "statsmodels: G / (G - 1) (N - 1) / (N - K)")
NESTED = ("{}: the fixed effects inside the groups do not count in K",
          "one dummy for each fixed effect, and all of them count in K")
SPREAD = ("standard deviation with N - 1", "standard deviation with N")
TWICE = ("reghdfe in Stata: the language family of the two sides, once",
         "the family of each side, and statsmodels counts both")


def logit(n, k):
    return lambda _: math.sqrt((n - 1) / (n - k))


def nested(n, k):
    """N rows, k coefficients that both count, and the effects inside the groups."""
    return lambda inside: math.sqrt((n - k) / (n - k - inside))


def twice(n, k):
    """N rows, k coefficients, and the families, which enter two times."""
    return lambda families: math.sqrt((n - k - families) / (n - k - 2 * families + 1))


# kind, paper, table, columns, systems, (the paper, the system), factor, what the
# factor needs that the paper does not print: the lowest and the highest to try
CASES = [
    ("convention", "10.1086_714778", "Table 2", [3], [CLAUDE, CODEX, OPENCODE, GLM],
     LOGIT, logit(512, 14), None),
    ("convention", "10.1086_714778", "Table 2", [4], [CLAUDE, CODEX, OPENCODE, GLM],
     LOGIT, logit(398, 14), None),
    ("convention", "10.1017_s0003055421000691", "Table 3", [0, 1, 2],
     [CODEX, OPENCODE, GLM, GLM_SWE],
     (NESTED[0].format("felm in R"), NESTED[1]), nested(2019, 3), (300, 435)),
    # GLM-5 with SWE-agent has the same two errors in the last column, but its code groups them by
    # municipality and not by region and year, so it is not here
    ("convention", "10.1111_ajps.12646", "Table 1", [2, 5, 8], [CLAUDE],
     (NESTED[0].format("felm in R"), NESTED[1]), nested(25642, 4), (12000, 13600)),
    ("convention", "10.1093_ej_ueab065", "Table 3", [0, 1, 2, 3], [CODEX3, CODEX, OPENCODE],
     (NESTED[0].format("reghdfe in Stata"), NESTED[1]), nested(6128, 160), (100, 300)),
    ("convention", "10.1111_ajps.12614", "Table 1", [0], [CLAUDE, CODEX3, CODEX, OPENCODE],
     SPREAD, lambda _: math.sqrt(239 / 240), None),
    ("repeated column", "10.1093_ej_ueab065", "Table 2", [0, 1, 2, 3, 4],
     [CODEX3, CODEX, OPENCODE], TWICE, twice(1669, 4), (40, 160)),
]


def fits(r, by):
    """Divided by the factor, it rounds to the printed one."""
    room = 0.5 * 10 ** -r["se_digits"] * (1 + 1e-9) + base.rounding(r["redone_se"]) / by
    return abs(r["redone_se"] / by - r["printed_se"]) <= room


def explained(good):
    """One row for each case."""
    for kind, paper, table, columns, systems, (theirs, ours), factor, unknown in CASES:
        mine = [r for r in good if r["paper"] == paper and r["table"] == table
                and int(r["column"]) in columns and r["system"] in systems]
        tries = range(unknown[0], unknown[1] + 1) if unknown else [0]
        count = {n: sum(fits(r, factor(n)) for r in mine) for n in tries}
        best = max(count.values())
        those = [n for n in tries if count[n] == best]
        yield {
            "kind": kind, "paper": paper.replace("_", "/", 1).replace("ej_", "ej/"),
            "table": table, "columns": " ".join(str(c + 1) for c in columns),
            "systems": len(systems), "in_the_paper": theirs, "in_the_system": ours,
            "factor": f"{factor(those[len(those) // 2]):.4f}",
            "groups_that_fit": f"{those[0]} to {those[-1]}" if unknown else "",
            "standard_errors": len(mine), "right_as_they_came": sum(r["ok"] for r in mine),
            "right_with_the_factor": best,
        }


def main(source, target):
    good = base.with_the_coefficient(base.read(source))
    rows = list(explained(good))
    for kind in ("convention", "repeated column"):
        some = [r for r in rows if r["kind"] == kind]
        for r in some:
            print(*[r[name] for name in list(r)[1:4] + list(r)[7:]], sep=" | ")
        before, after = (sum(r[name] for r in some)
                         for name in ("right_as_they_came", "right_with_the_factor"))
        print(f"{kind}: {after - before} that were wrong are right with the factor\n")
    print(f"wrong beside a right coefficient, in all: {sum(not r['ok'] for r in good)}")
    with open(target, "w", newline="", encoding="utf-8") as out:
        write = csv.DictWriter(out, list(rows[0]), lineterminator="\n")
        write.writeheader()
        write.writerows(rows)


if __name__ == "__main__":
    main(*sys.argv[1:])
