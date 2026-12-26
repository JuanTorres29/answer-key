#!/bin/bash
# Each function runs alone, for a minute and a half at most, as a user with no rights and with no network.
# /tmp/w has data.json, child.py and cases/; the answers go to /tmp/out.
python3 -m venv /tmp/v && /tmp/v/bin/pip install -q numpy scipy pandas
sudo useradd -m tryer
chmod -R a+rX /tmp/w /tmp/v
mkdir -p /tmp/out /tmp/err
ls /tmp/w/cases | xargs -P "$(nproc)" -I{} sh -c '
  sudo unshare -n -- sudo -u tryer env -i HOME=/home/tryer PATH=/usr/bin:/bin OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
    prlimit --as=6000000000 --fsize=50000000 timeout -k 5 90 /tmp/v/bin/python /tmp/w/child.py /tmp/w/cases/{} /tmp/w/data.json \
    > /tmp/out/{} 2> /tmp/err/{} < /dev/null || true'
ls /tmp/out | wc -l
find /tmp/err -size +0 | wc -l
