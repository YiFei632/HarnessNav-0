#!/bin/bash
# Full benchmark evaluation - 3000 episodes with 8 workers

unset EPISODES_PER_DOMAIN  # Use evaluator default: all episodes
export WORKERS=8
export MAX_STEPS=300
export RENDER_TOPDOWN="render-topdown"

bash /media/fishyu/fish-14tb-12/YiFei/vector-os-nano/scripts/run_benchmark_evaluation.sh
