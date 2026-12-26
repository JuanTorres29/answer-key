#!/bin/bash
# Each package runs in its own environment; results.jsonl has one line per package and method.
base=/tmp/base
uv venv -q --python 3.12 $base && VIRTUAL_ENV=$base uv pip install -q numpy scipy pandas
list=${*:-$($base/bin/python field/field.py --list)}
n=0
for p in $list; do
  n=$((n + 1)); echo "=== $p" >> /tmp/notes.txt; python=$base/bin/python; more=
  if [[ $p == npm:* ]]; then
    more=/tmp/npm/$n; mkdir -p $more; cp field/bridge.mjs $more/; echo '{"type":"module","private":true}' > $more/package.json
    (cd $more && npm install --ignore-scripts --no-audit --no-fund --silent "${p#npm:}") >> /tmp/notes.txt 2>&1; ok=$?
  else
    uv venv -q --python "$([[ $p == trikit || $p == econtools || $p == FixedEffectModel || $p == kaplanmeier ]] && echo 3.11 || echo 3.12)" /tmp/envs/$n
    old=; [[ $p == trikit || $p == econtools || $p == FixedEffectModel ]] && old='numpy<2 pandas<2 matplotlib'
    torch=; [[ $p == torchsurv || $p == pycox || $p == survivalgpu ]] && torch='torch<2.9 --extra-index-url https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match'
    [[ $p == svy ]] && torch=rdata
    VIRTUAL_ENV=/tmp/envs/$n uv pip install -q $torch --only-binary :all: "$p" ${old:-numpy pandas pyarrow polars} scipy 2>> /tmp/notes.txt; ok=$?
    python=/tmp/envs/$n/bin/python
  fi
  if [ $ok = 0 ]; then
    timeout 900 $python field/field.py "$p" $more >> /tmp/results.jsonl 2>> /tmp/notes.txt || echo "{\"package\": \"$p\", \"error\": \"did not finish\"}" >> /tmp/results.jsonl
  else
    echo "{\"package\": \"$p\", \"error\": \"did not install\"}" >> /tmp/results.jsonl
  fi
  echo "$n done"; rm -rf /tmp/envs/$n /tmp/npm/$n
done
