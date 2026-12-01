#!/bin/bash
set -euo pipefail
ROOT="/media/fishyu/fish-14tb-12/YiFei/vector-os-nano"
LOG_ROOT="/media/fishyu/fish-14tb-12/benchmark_outputs/astar_ablation_$(date +%Y%m%d_%H%M%S)"
mkdir -p "${LOG_ROOT}/logs"
NAVIGATION_BACKEND=astar \
  BENCHMARK_OUTPUT_DIR="${LOG_ROOT}" MAX_STEPS=150 WORKERS=8 \
  bash "${ROOT}/scripts/run_benchmark_evaluation.sh"
