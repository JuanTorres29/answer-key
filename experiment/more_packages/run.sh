#!/bin/bash
# Installs each package in a place of its own and calls it: run.sh inputs.json outputs.jsonl
#
# ONLY in a machine that you can throw away: these are packages of strangers. It needs uv, node, R,
# julia and the packages of requirements.txt. What went wrong is in outputs.jsonl.notes.
here=$(cd "$(dirname "$0")" && pwd) inputs=$(realpath "$1") outputs=$(realpath "$2")
work=$(mktemp -d)
export here inputs work

from_pypi() {
  place=$(mktemp -d) python=3.12 with=(numpy pandas polars pyarrow scipy) how=(--only-binary :all:)
  case $1 in
    torchsurv | survivalgpu) with+=("torch<2.9") how+=(--extra-index-url https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match) ;;
    trikit | econtools | FixedEffectModel) python=3.11 with=("numpy<2" "pandas<2" matplotlib scipy) ;;
    kaplanmeier) python=3.11 ;;
    nipype | rapidtide) with=(setuptools) how=() ;;
    nltools) python=3.11 with=("numpy<2" setuptools) how=() ;;
    WORC) python=3.11 with=("numpy<2" scipy scikit-learn imbalanced-learn setuptools) how=(--no-deps) ;;
  esac
  uv venv -q --python "$python" "$place" && export VIRTUAL_ENV=$place || return
  if [ "$1" = WORC ]; then uv pip install -q "${with[@]}" && with=(); fi
  uv pip install -q "${how[@]}" "$1" "${with[@]}" && cd "$place" &&
    timeout 1200 bin/python "$here/calls.py" "$1" "$inputs" > "$work/${1//\//_}.python"
}
from_npm() {
  place=$(mktemp -d) && cp "$here/calls.mjs" "$place" && cd "$place" && echo '{"type": "module", "private": true}' > package.json &&
    npm install --ignore-scripts --no-audit --no-fund --silent "$1" &&
    timeout 1200 node calls.mjs "$1" "$inputs" > "$work/${1//\//_}.npm"
}
export -f from_pypi from_npm
{
  python3 "$here/calls.py" --list | xargs -P 4 -I{} bash -c 'from_pypi "$1" 2>&1 | sed "s|^|$1: |"' _ {}
  node "$here/calls.mjs" --list | xargs -P 4 -I{} bash -c 'from_npm "$1" 2>&1 | sed "s|^|$1: |"' _ {}
  Rscript -e 'install.packages("jsonlite", quiet = TRUE); list <- system2("Rscript", c(commandArgs(TRUE), "--list"), stdout = TRUE); for (p in list) try(install.packages(p, quiet = TRUE))' "$here/calls.R"
  Rscript "$here/calls.R" "$inputs" "$work/all.r"
  julia "$here/calls.jl" "$inputs" "$work/all.julia"
} > "$outputs.notes" 2>&1
cat "$work"/*.python "$work"/*.npm "$work"/all.* > "$outputs"
wc -l "$outputs"
