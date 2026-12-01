#!/bin/bash
# Quick test launcher - runs 1 episode per domain for testing

export EPISODES_PER_DOMAIN=1
export WORKERS=1
export MAX_STEPS=300
export RENDER_TOPDOWN="no-render-topdown"

bash /media/fishyu/fish-14tb-12/YiFei/vector-os-nano/scripts/run_benchmark_evaluation.sh
