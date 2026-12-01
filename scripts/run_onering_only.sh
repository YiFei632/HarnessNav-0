#!/bin/bash
set -euo pipefail

# Run the benchmark with the OneRING-backed policy on four dedicated ports.
# This intentionally selects OneRING and never selects the A* ablation.
ROOT="/media/fishyu/fish-14tb-12/YiFei/vector-os-nano"
ONERING_PORTS_CSV="7811,7812,7813,7814" \
  NAVIGATION_BACKEND=onering \
  WORKERS=8 \
  ONERING_MAX_STEPS=80 \
  MAX_STEPS=80 \
  bash "${ROOT}/scripts/run_benchmark_evaluation.sh" "$@"
