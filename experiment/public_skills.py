"""What the public skills for assistants say about four of the methods.

    python -m experiment.public_skills find     # needs gh, and takes about seven minutes
    python -m experiment.public_skills read

`find` asks GitHub's search for files that name a function that fits one of the methods. `read` gets
their text, keeps those that are in a skill and have the code that fits the method, and asks two
things with plain rules: does the text name the option that moves the number, and does it bring the
printed result of one of the examples that everybody uses? When in doubt the rules say yes. Nothing
of what comes down is run.

GitHub gives a hundred files for each search, so this is a sample, and it changes every day. The
table in results/ is of 25 December 2026. The list of files stays out, because it names people.
Newey-West errors were tried too and are not in the table: there were 22 texts, and what they say
about small samples is about other errors.
"""

import csv
import hashlib
import json
import pathlib
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORK = ROOT / ".cache" / "public_skills"
TABLE = ROOT / "results" / "public_skills.csv"

SEARCHES = {
    "cox_regression": [
        "coxph", "CoxPHFitter", "PHReg", "CoxPHSurvivalAnalysis", "stcox", "PROC PHREG",
    ],
    "icc_agreement": ["intraclass_corr", "icc(", "intraclass"],
    "random_effects": ["metafor", "DerSimonian", "metagen", "rma("],
    "ols_cluster": ["vcovCL", "cov_type='cluster'", "vce(cluster", "feols", "cluster-robust"],
}
SKILL = r"(^|/)skill[^/]*\.md$|(^|/)[^/]*skills?[^/]*/"

# The code that fits the method, and words that have to be there for the code to be about it.
FITS = {
    "cox_regression": (
        r"coxph\s*\(|CoxPHFitter\s*\(|PHReg\s*\(|CoxPHSurvivalAnalysis\s*\(|proc\s+phreg|\bstcox\b",
        r"cox|hazard",
    ),
    "icc_agreement": (
        r"\bicc\s*\(|intraclass_corr\s*\(|^\s*\.?\s*icc\s+\w+\s+\w+|/ICC",
        r"intraclass|intra-class|rater|reliability",
    ),
    "random_effects": (
        r"\brma(\.uni|\.mv)?\s*\(|metagen\s*\(|metabin\s*\(|metacont\s*\(|combine_effects\s*\("
        r"|meta\s+summarize|\bmetan\s+\w+",
        r"meta-?\s?analy",
    ),
    "ols_cluster": (
        r"vcovCL\s*\(|cov_type\s*=\s*['\"]cluster|(vce|cluster)\s*\(\s*cluster|vce\(cl"
        r"|feols\s*\([^)]*(cluster|vcov)|,\s*cluster\(\w+\)",
        r"standard errors?|regress|\bSEs?\b",
    ),
}
# What to do with ties; which of the forms; how the spread between studies is estimated; the
# correction for a small sample, or at least a warning about few clusters.
OPTION = {
    "cox_regression": (
        r"\bties\s*=|\bties\b\W{0,3}(option|argument|method|handling)|tie[- ]handling|cox ties"
        r"|tied (event|survival|failure|death|time)|(handling|treatment|method) (of|for) (tied|ties)"
        r"|(efron|breslow)\W{0,4}s? (method|approx\w*|tie|ties)|cox ph with ties"
        r"|(efron|breslow)\W{1,5}(or |and |vs\.? )?\W{0,3}(efron|breslow|exact)"
    ),
    "icc_agreement": (
        r"consistency|absolute[- ]agreement|ICC\s*\(\s*[123A-C]\s*,\s*[1k]|\bICC[123]k?\b"
        r"|two-?way|one-?way"
    ),
    "random_effects": r"\bREML\b|DerSimonian|\bDL\b|Paule|Sidik|Hartung|Knapp|\bHKSJ\b",
    "ols_cluster": (
        r"(small|finite)[- ]sample (correct|adjust|factor)|few clusters|\bCRV?[0-3]\b"
        r"|degrees?[- ]of[- ]freedom (correct|adjust)|\bdo?f[-_ ](correct|adjust)|cadjust"
        r"|\bssc\s*[(=]|use_correction|debiased\s*=|G\s*/\s*\(\s*G"
    ),
}
# Results in print of the examples that everybody uses, cut or rounded: remission of leukaemia, `lung`
# and `rossi`; Shrout and Fleiss; the BCG trials and `ThirdWave`; Petersen's panel.
KNOWN = {
    "cox_regression": r"1\.572|1\.509|1\.628|4\.8(17|2)\b|4\.523|0\.588\d?|[-−]0\.531|[-−]0\.379",
    "icc_agreement": r"\.(1657|289[78]|7148|442[78]|620[01]|9093)|\.29\b[^\n]{0,60}\.71\b",
    "random_effects": r"[-−]0?\.714\d|\.4894|\.3132|\.3088|92\.22|152\.23|\.5771",
    "ols_cluster": r"\.050[56]\d?\b|\.0535\d?|\.0334\b|\.03339|\.0284|\.0286",
}


def find():
    """Writes the list of files that the search gives."""
    files = set()
    for method, words in SEARCHES.items():
        for word in words:
            for where in (["--filename", "SKILL.md"], ["skills", "--extension", "md"]):
                command = ["gh", "search", "code", word, *where, "--limit", "100"]
                for _ in range(4):
                    done = subprocess.run(
                        [*command, "--json", "repository,path"], capture_output=True, encoding="utf-8"
                    )
                    if done.returncode == 0:
                        break
                    time.sleep(25)  # the search allows ten questions a minute
                else:
                    raise SystemExit(done.stderr)
                files |= {
                    (one["repository"]["nameWithOwner"], one["path"])
                    for one in json.loads(done.stdout)
                }
                time.sleep(7)
        print(method, len(files), flush=True)
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "files.json").write_text(json.dumps(sorted(files)), encoding="utf-8")


def _text(file):
    repository, path = file
    kept = WORK / (hashlib.sha1(f"{repository}/{path}".encode()).hexdigest()[:16] + ".md")
    if not kept.exists():
        url = f"https://raw.githubusercontent.com/{repository}/HEAD/{urllib.parse.quote(path)}"
        try:
            kept.write_bytes(urllib.request.urlopen(url, timeout=40).read())
        except OSError:
            return file, None
    return file, kept.read_text(encoding="utf-8", errors="replace")


def says(method, text):
    """None if the text does not fit the method. If it does: names the option, brings a result."""
    code, about = FITS[method]
    if not (re.search(code, text, re.I | re.M) and re.search(about, text, re.I)):
        return None
    return bool(re.search(OPTION[method], text, re.I)), bool(re.search(KNOWN[method], text))


def read():
    files = [tuple(one) for one in json.loads((WORK / "files.json").read_text(encoding="utf-8"))]
    files = [(repository, path) for repository, path in files if re.search(SKILL, path, re.I)]
    with ThreadPoolExecutor(8) as pool:
        texts = {file: text for file, text in pool.map(_text, files) if text}
    different = {}  # a skill that many copied counts once
    for (repository, _), text in sorted(texts.items()):
        different.setdefault(re.sub(r"\W+", "", text).lower(), (repository, text))
    rows, fitting = [], {}
    for method in FITS:
        said = {
            (repository, plain): one
            for plain, (repository, text) in different.items()
            if (one := says(method, text)) is not None
        }
        for text, (_, known) in said.items():
            fitting[text] = fitting.get(text, False) or known
        rows.append({
            "method": method,
            "texts": len(said),
            "repositories": len({repository for repository, _ in said}),
            "name_the_option": sum(option for option, _ in said.values()),
            "bring_a_known_result": sum(known for _, known in said.values()),
        })
    rows.append({
        "method": "any of the four",  # a text can fit two
        "texts": len(fitting),
        "repositories": len({repository for repository, _ in fitting}),
        "name_the_option": "",
        "bring_a_known_result": sum(fitting.values()),
    })
    with open(TABLE, "w", encoding="utf-8", newline="") as f:
        table = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        table.writeheader()
        table.writerows(rows)
    for row in rows:
        print(*row.values())


if __name__ == "__main__":
    {"find": find, "read": read}[sys.argv[1]]()
