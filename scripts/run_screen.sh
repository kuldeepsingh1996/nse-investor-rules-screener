#!/usr/bin/env bash
# Full refresh: fetch -> screen -> rules -> pick -> report -> evals.
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"
OUT="${OUT:-$D/../output/}"
mkdir -p "$OUT"
# make OUT absolute: the script cd's into scripts/ below, so a relative path would break
export OUT="$(cd "$OUT" && pwd)/"
rm -rf /tmp/data && mkdir -p /tmp/data
cd "$D"
python3 -W ignore fetch.py
python3 -W ignore fetch2.py
python3 -W ignore screen.py > /dev/null
python3 -W ignore rules.py
python3 -W ignore pick.py
python3 -W ignore hist.py > /dev/null
python3 -W ignore report.py
python3 -W ignore "$D/../evals/run_evals.py" | tee "$OUT/eval_summary.md"
