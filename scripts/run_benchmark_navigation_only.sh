#!/bin/bash
set -euo pipefail
ROOT="/media/fishyu/fish-14tb-12/YiFei/vector-os-nano"
SOURCE="/media/fishyu/fish-14tb-12/YiFei/interactive-baseline/scripts/InteractiveNav/benchmarks/interactive_nav_v3_procthor10k_val_release_v1_2"
BUNDLE="/media/fishyu/fish-14tb-12/benchmark_cache/navigation_only_v1"
conda run --no-capture-output -n mlspaces python "${ROOT}/scripts/create_navigation_only_benchmark.py" --source "${SOURCE}" --output "${BUNDLE}"
BENCHMARK_BUNDLE="${BUNDLE}" EPISODES_PER_DOMAIN="" WORKERS=8 MAX_STEPS=300 \
  bash "${ROOT}/scripts/run_benchmark_evaluation.sh"
