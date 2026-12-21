#!/bin/bash
# Geprüfte größere Effektgruppen v5, 60k RCT-Daten vorhanden; derselbe ZZ-/TF-Plan wie beim v4-Lauf.
set -euo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
PIPELINE_LOG="$ROOT/prescriptive/data/PSP_bpic17_sim_v5_kontext_rct60k_pipeline.log"
if [ -e "$PIPELINE_LOG" ]; then
    printf 'Pipeline-Log existiert bereits: %s\n' "$PIPELINE_LOG" >&2
    exit 1
fi
cd "$ROOT/process-simulation-engine"
exec .venv/bin/python -u "$ROOT/prescriptive/scripts/train_sim_v4_rct.py" --mode train-existing \
    --dataset-name bpic17_sim_v5_kontext --case-prefix V5R \
    --data "$ROOT/prescriptive/data/rct_bpic17_sim_v5_kontext_60k" \
    --out "$ROOT/prescriptive/scripts/results_100k/bpic17_sim_v5_kontext_20261203" \
    --tag bpic17_sim_v5_kontext_rct60k_zz_tf20_abfall_teil1 --epochs 70 > "$PIPELINE_LOG" 2>&1
