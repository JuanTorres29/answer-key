"""Packages that few people know: do they give the published number too?

The pilot ran 18 packages that many people use (`bank/packages.py`, `r/packages.R`). Here are the
others, called as their users would. Each one gets the published examples of a method and twenty data
sets made up for it, and what it gives is compared with what the key gives on the same data.

    python -m experiment.more_packages.inputs inputs.json
    bash experiment/more_packages/run.sh inputs.json outputs.jsonl
    python -m experiment.more_packages.table inputs.json outputs.jsonl     writes the table
    python -m experiment.more_packages.table                               counts it

run.sh installs dozens of packages of strangers. Do it only in a machine that you can throw away:
`.github/workflows/more_packages.yml` does it in one of GitHub.

How they were chosen, on 25 December 2026:

- PyPI: every name with a word of these methods in it, if the package had a version since March 2025
  and its page names one of the methods. Then a few with more users, which I looked for by name.
- npm: what 26 searches found, with 60 results each, if it does the calculation itself.
- CRAN and Julia: the ones that I know or that their catalogs list for these methods. No program
  chose them, so another person would have a somewhat different list.
- Four more for one line. Several functions of `experiment/by_hand/` had the same mistake, and I
  looked for the packages that had it too: nipype, nltools, rapidtide and WORC.

Eight could not be installed, or I did not know how to call them: pycox, kaplan-meier (npm), survMisc,
rel, altmeta, epiR, maxcombo and TeachingSampling. They are not in the table.
"""
