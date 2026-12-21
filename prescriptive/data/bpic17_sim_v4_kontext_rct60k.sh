#!/bin/bash
# Ein neuer Lauf: 60k RCT-Fälle mit v4, danach ZZ von Grund auf; TF 20 Epochen 1.0, dann −0.02 bis Epoche 70.
# Im tmux starten; alle Ausgaben liegen im Projekt, der Lauf setzt keine globalen Kataloge um.
set -euo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
PIPELINE_LOG="$ROOT/prescriptive/data/PSP_bpic17_sim_v4_kontext_rct60k_pipeline.log"
if [ -e "$PIPELINE_LOG" ]; then
    printf 'Pipeline-Log existiert bereits: %s\n' "$PIPELINE_LOG" >&2
    exit 1
fi
cd "$ROOT/process-simulation-engine"
exec .venv/bin/python -u "$ROOT/prescriptive/scripts/train_sim_v4_rct.py" > "$PIPELINE_LOG" 2>&1
