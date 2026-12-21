#!/bin/bash
# Derselbe v5-RCT-Datensatz; neuer TF-Plan: Epoche 1–10 bei 1.0, Epoche 11 bei 0.95, Epoche 30 bei 0.
set -euo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
PIPELINE_LOG="$ROOT/prescriptive/data/PSP_bpic17_sim_v5_kontext_rct60k_tf10_step005_pipeline.log"
if [ -e "$PIPELINE_LOG" ]; then
    printf 'Pipeline-Log existiert bereits: %s\n' "$PIPELINE_LOG" >&2
    exit 1
fi
cd "$ROOT/process-simulation-engine"
exec .venv/bin/python -u "$ROOT/prescriptive/scripts/train_sim_v4_rct.py" --mode train-existing \
    --dataset-name bpic17_sim_v5_kontext --case-prefix V5R \
    --data "$ROOT/prescriptive/data/rct_bpic17_sim_v5_kontext_60k" \
    --out "$ROOT/prescriptive/scripts/results_100k/bpic17_sim_v5_kontext_20261203/tf10_step005" \
    --tag bpic17_sim_v5_kontext_rct60k_zz_tf10_step005_teil1 \
    --epochs 30 --tf-hold-epochs 10 --tf-step 0.05 > "$PIPELINE_LOG" 2>&1
