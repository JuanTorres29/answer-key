"""Looks on GitHub for Python functions that do eight of the methods, and gets their text.

    python -m experiment.by_hand.find search     # asks for each name, about ten minutes
    python -m experiment.by_hand.find get        # downloads the files, as text; nothing is run
    python -m experiment.by_hand.find dates      # when each file was last changed

It needs gh. The search gives a hundred files for each name, and only from repositories with some
recent activity, so this is a sample, and it changes every day.
"""

import hashlib
import json
import pathlib
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

WORK = pathlib.Path(__file__).resolve().parents[2] / ".cache" / "by_hand"
RAW = WORK / "raw"

NAMES = {
    "benjamini_hochberg": [
        "benjamini_hochberg",
        "fdr_bh",
        "bh_correction",
        "bh_fdr",
        "bh_adjust",
        "benjamini_hochberg_correction",
        "fdr_correction",
    ],
    "kaplan_meier": [
        "kaplan_meier",
        "kaplan_meier_estimator",
        "compute_kaplan_meier",
        "km_estimator",
        "km_curve",
        "kaplan_meier_curve",
    ],
    "logrank_test": ["logrank_test", "log_rank_test", "logrank", "compute_logrank"],
    "random_effects": [
        "dersimonian_laird",
        "random_effects_meta",
        "random_effects_meta_analysis",
        "pool_random_effects",
        "random_effects_pool",
        "dl_random_effects",
    ],
    "mantel_haenszel": [
        "mantel_haenszel",
        "mantel_haenszel_or",
        "mantel_haenszel_odds_ratio",
        "cochran_mantel_haenszel",
    ],
    "icc_agreement": [
        "compute_icc",
        "intraclass_correlation",
        "calculate_icc",
        "icc_2_1",
        "icc21",
        "icc_a1",
    ],
    "ols_cluster": [
        "cluster_robust_se",
        "clustered_se",
        "cluster_robust",
        "cluster_se",
        "clustered_standard_errors",
        "cluster_robust_vcov",
        "ols_cluster",
    ],
    "mack_chain_ladder": [
        "chain_ladder",
        "chainladder",
        "mack_chain_ladder",
        "mack_standard_error",
        "chain_ladder_reserve",
    ],
}


def gh(*words, **more):
    return subprocess.run(["gh", *words], capture_output=True, encoding="utf-8", **more)


def search():
    WORK.mkdir(parents=True, exist_ok=True)
    found = {}
    for method, names in NAMES.items():
        for name in names:
            for _ in range(5):
                done = gh(
                    "search", "code", f"def {name}", "--extension", "py", "--limit", "100",
                    "--json", "repository,path",
                )  # fmt: skip
                if done.returncode == 0:
                    break
                time.sleep(30)
            else:
                print(method, name, "no answer", done.stderr[:200], flush=True)
                continue
            for one in json.loads(done.stdout):
                methods = found.setdefault(
                    f"{one['repository']['nameWithOwner']}|{one['path']}", []
                )
                if method not in methods:
                    methods.append(method)
            time.sleep(7)
        print(time.strftime("%H:%M"), method, len(found), flush=True)
    (WORK / "files.json").write_text(json.dumps(found, indent=0), encoding="utf-8")


def text_of(key):
    repo, path = key.split("|", 1)
    kept = RAW / (hashlib.sha1(key.encode()).hexdigest()[:16] + ".txt")
    if not kept.exists():
        url = f"https://raw.githubusercontent.com/{repo}/HEAD/{urllib.parse.quote(path)}"
        ask = urllib.request.Request(url, headers={"User-Agent": "answer-key/1.0"})
        try:
            kept.write_bytes(urllib.request.urlopen(ask, timeout=40).read(3_000_000))
        except OSError as e:
            return key, str(e)[:80]
    return key, None


def get():
    RAW.mkdir(exist_ok=True)
    keys = list(json.loads((WORK / "files.json").read_text(encoding="utf-8")))
    with ThreadPoolExecutor(6) as pool:
        bad = [(k, e) for k, e in pool.map(text_of, keys) if e]
    print(len(keys), "files,", len(bad), "not there")


def ask_dates(keys):
    parts = []
    for i, key in enumerate(keys):
        repo, path = key.split("|", 1)
        owner, name = repo.split("/")
        parts.append(
            f"r{i}: repository(owner: {json.dumps(owner)}, name: {json.dumps(name)}) {{ createdAt "
            f"defaultBranchRef {{ target {{ ... on Commit {{ history(first: 1, path: {json.dumps(path)}) "
            f"{{ nodes {{ committedDate }} }} }} }} }} }}"
        )
    query = json.dumps({"query": "query { " + " ".join(parts) + " }"})
    done = gh("api", "graphql", "--input", "-", input=query)
    try:
        return json.loads(done.stdout).get("data") or {}
    except ValueError:
        return {}


def dates():
    cases = json.loads((WORK / "cases.json").read_text(encoding="utf-8"))
    keys = list(dict.fromkeys(w for c in cases for w in c["where"]))
    have = {}
    for at in range(0, len(keys), 25):
        some = keys[at : at + 25]
        data = ask_dates(some) or ask_dates(some)
        for i, key in enumerate(some):
            r = data.get(f"r{i}") or {}
            history = ((r.get("defaultBranchRef") or {}).get("target") or {}).get("history") or {}
            changed = (history.get("nodes") or [{}])[0].get("committedDate", "")
            have[key] = {"created": r.get("createdAt", "")[:10], "changed": changed[:10]}
    (WORK / "dates.json").write_text(json.dumps(have), encoding="utf-8")
    print(len(have), "files,", sum(not v["changed"] for v in have.values()), "without a date")


if __name__ == "__main__":
    {"search": search, "get": get, "dates": dates}[sys.argv[1]]()
