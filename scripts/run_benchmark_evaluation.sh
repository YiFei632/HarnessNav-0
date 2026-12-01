#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Vector Robotics

################################################################################
# One-Click Launcher for Vector OS Nano Benchmark Evaluation
#
# This script:
# 1. Starts OneRING model server (conda env: onering)
# 2. Starts MolmoSpaces bridge server (conda env: mlspaces)
# 3. Runs benchmark evaluation (conda env: mlspaces)
# 4. Automatically manages all processes and cleanup
################################################################################

set -euo pipefail  # Exit on error, including failures before tee

# ==============================================================================
# Configuration
# ==============================================================================

# Paths
VECTOR_ROOT="/media/fishyu/fish-14tb-12/YiFei/vector-os-nano"
ONERING_ROOT="/media/fishyu/fish-14tb-12/YiFei/OneRING"
MOLMOSPACES_ROOT="/media/fishyu/fish-14tb-12/YiFei/molmospaces"
INTERACTIVE_BASELINE_ROOT="/media/fishyu/fish-14tb-12/YiFei/interactive-baseline"

# OneRING Configuration
ONERING_CHECKPOINT="${ONERING_ROOT}/checkpoints/OneRING/ring_model_step_40356421.ckpt"
ONERING_SIGLIP="${ONERING_ROOT}/checkpoints/SigLIP"
ONERING_DEBUG_DIR="/media/fishyu/fish-14tb-12/YiFei/OneRING_Debug"
IFS=',' read -r -a ONERING_PORTS <<< "${ONERING_PORTS_CSV:-7801,7802,7803,7804}"
ONERING_GPUS=(1 2 3 5)

# MolmoSpaces Configuration
# Keep downloaded archives and extracted resources on the large data disk,
# rather than the user's root filesystem.
MLSPACES_CACHE_DIR="/media/fishyu/fish-14tb-12/benchmark_cache/molmo-spaces-resources"
MLSPACES_ASSETS_DIR="${MOLMOSPACES_ROOT}/molmo-spaces-resources"
MOLMOSPACES_PORT="${MOLMOSPACES_PORT:-8766}"  # Default to 8766, can override with env var

# Benchmark Configuration
BENCHMARK_OUTPUT_DIR="${BENCHMARK_OUTPUT_DIR:-/media/fishyu/fish-14tb-12/benchmark_outputs/vector_policy_$(date +%Y%m%d_%H%M%S)}"
EPISODES_PER_DOMAIN="${EPISODES_PER_DOMAIN:-}"  # Empty means evaluator default (all)
# Defaults match the multi-GPU full-evaluation setup.  The quick-test wrapper
# overrides these values explicitly before calling this script.
MAX_STEPS="${MAX_STEPS:-300}"
WORKERS="${WORKERS:-8}"
RENDER_TOPDOWN="${RENDER_TOPDOWN:-no-render-topdown}"
NAVIGATION_BACKEND="${NAVIGATION_BACKEND:-onering}"

# Log files
LOG_DIR="${BENCHMARK_OUTPUT_DIR}/logs"
ONERING_LOG="${LOG_DIR}/onering.log"
MOLMOSPACES_LOG="${LOG_DIR}/molmospaces.log"
BENCHMARK_LOG="${LOG_DIR}/benchmark.log"

# PID tracking
ONERING_PIDS=()
MOLMOSPACES_PID=""

# ==============================================================================
# Utility Functions
# ==============================================================================

print_banner() {
    echo "════════════════════════════════════════════════════════════════════════"
    echo "  Vector OS Nano Benchmark Evaluation - One-Click Launcher"
    echo "════════════════════════════════════════════════════════════════════════"
    echo ""
}

print_step() {
    echo ""
    echo "────────────────────────────────────────────────────────────────────────"
    echo "  $1"
    echo "────────────────────────────────────────────────────────────────────────"
}

print_info() {
    echo "[INFO] $1"
}

print_success() {
    echo "[SUCCESS] ✓ $1"
}

print_error() {
    echo "[ERROR] ✗ $1" >&2
}

cleanup() {
    print_step "Cleaning up processes..."

    for pid in "${ONERING_PIDS[@]}"; do
        if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
            print_info "Stopping OneRING server (PID: $pid)"
            kill "$pid" 2>/dev/null || true
            wait "$pid" 2>/dev/null || true
        fi
    done

    if [ ! -z "$MOLMOSPACES_PID" ] && kill -0 $MOLMOSPACES_PID 2>/dev/null; then
        print_info "Stopping MolmoSpaces bridge (PID: $MOLMOSPACES_PID)"
        kill $MOLMOSPACES_PID 2>/dev/null || true
        wait $MOLMOSPACES_PID 2>/dev/null || true
    fi

    print_success "Cleanup complete"
}

trap cleanup EXIT INT TERM

check_conda() {
    if ! command -v conda &> /dev/null; then
        print_error "conda not found. Please install Miniconda/Anaconda."
        exit 1
    fi
}

check_conda_env() {
    local env_name=$1
    if ! conda env list | grep -q "^${env_name} "; then
        print_error "Conda environment '${env_name}' not found."
        print_info "Please create it first."
        exit 1
    fi
}

wait_for_server() {
    local name=$1
    local url=$2
    local max_wait=$3
    local wait_time=0

    print_info "Waiting for ${name} to be ready..."

    while [ $wait_time -lt $max_wait ]; do
        if curl -s -f -X POST "${url}" > /dev/null 2>&1; then
            print_success "${name} is ready!"
            return 0
        fi
        sleep 2
        wait_time=$((wait_time + 2))
        echo -n "."
    done

    echo ""
    print_error "${name} failed to start within ${max_wait} seconds"
    return 1
}

# ==============================================================================
# Main Execution
# ==============================================================================

main() {
    print_banner

    # The local benchmark/model stack must not inherit a host SOCKS proxy
    # (commonly 127.0.0.1:7890).  Several Python HTTP clients do not support
    # the ``socks://`` scheme and fail before local inference starts.
    unset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy

    # Create output and log directories
    mkdir -p "${LOG_DIR}"
    mkdir -p "${ONERING_DEBUG_DIR}"
    mkdir -p "${MLSPACES_CACHE_DIR}"

    print_info "Output directory: ${BENCHMARK_OUTPUT_DIR}"
    print_info "Episodes per domain: ${EPISODES_PER_DOMAIN}"
    print_info "Workers: ${WORKERS}"


    # Check prerequisites
    print_step "Checking prerequisites"
    check_conda
    check_conda_env "ring"
    check_conda_env "mlspaces"
    check_conda_env "vector"
    print_success "All conda environments found"

    if ! conda run --no-capture-output -n mlspaces python -c 'import mujoco' >/dev/null 2>&1; then
        print_error "MuJoCo is not installed in conda environment 'mlspaces'"
        print_info "Install it with: conda run -n mlspaces python -m pip install 'mujoco~=3.5.0'"
        exit 1
    fi
    print_success "MuJoCo import works in environment 'mlspaces'"
    if ! conda run --no-capture-output -n mlspaces python -c 'import skimage' >/dev/null 2>&1; then
        print_error "scikit-image is not installed in conda environment 'mlspaces'"
        print_info "Install it with: conda run -n mlspaces python -m pip install scikit-image"
        exit 1
    fi
    print_success "scikit-image import works in environment 'vector'"
    for module in lxml gymnasium; do
        if ! conda run --no-capture-output -n mlspaces python -c "import ${module}" >/dev/null 2>&1; then
            print_error "${module} is not installed in conda environment 'mlspaces'"
            print_info "Install it with: conda run -n mlspaces python -m pip install ${module}"
            exit 1
        fi
    done
    print_success "lxml and gymnasium imports work in environment 'vector'"

    # Check paths
    if [ ! -f "${ONERING_CHECKPOINT}" ]; then
        print_error "OneRING checkpoint not found: ${ONERING_CHECKPOINT}"
        exit 1
    fi

    if [ ! -d "${MLSPACES_ASSETS_DIR}" ]; then
        print_error "MolmoSpaces assets not found: ${MLSPACES_ASSETS_DIR}"
        exit 1
    fi

    print_success "All required files found"
    if ! PYTHONPATH="/media/fishyu/fish-14tb-12/YiFei/GroundingDINO:${PYTHONPATH:-}" \
        conda run --no-capture-output -n mlspaces python -c 'from transformers import BertModel; assert hasattr(BertModel, "get_extended_attention_mask"); from groundingdino.util.inference import predict' >/dev/null 2>&1; then
        print_error "GroundingDINO Python dependencies are unavailable in environment 'mlspaces'"
        print_info "Install with: conda run -n mlspaces python -m pip install supervision transformers addict yapf pycocotools"
        exit 1
    fi
    print_success "GroundingDINO inference imports work in environment 'mlspaces'"

    # -------------------------------------------------------------------------
    # Step 1: Start OneRING Server
    # -------------------------------------------------------------------------
    print_step "Step 1/3: Starting OneRING Model Server"
    if [ "${NAVIGATION_BACKEND}" = "astar" ]; then
        print_info "A* ablation selected; skipping OneRING servers"
        ONERING_URL_LIST=()
    else
    ONERING_URL_LIST=()
    for i in "${!ONERING_PORTS[@]}"; do
        port="${ONERING_PORTS[$i]}"; gpu="${ONERING_GPUS[$i]}"
        log_file="${LOG_DIR}/onering_${port}.log"
        debug_dir="${ONERING_DEBUG_DIR}/${port}"; mkdir -p "${debug_dir}"
        CUDA_VISIBLE_DEVICES="${gpu}" MPLCONFIGDIR="/tmp/matplotlib-onering-${port}" \
        conda run --no-capture-output -n ring \
        python "${VECTOR_ROOT}/scripts/onering_model_server.py" \
            --repository "${ONERING_ROOT}" --checkpoint "${ONERING_CHECKPOINT}" \
            --siglip-dir "${ONERING_SIGLIP}" --debug-dir "${debug_dir}" \
            --device cuda:0 --max-seq-len 128 --max-steps "${ONERING_MAX_STEPS:-100}" \
            --host 127.0.0.1 --port "${port}" > "${log_file}" 2>&1 &
        ONERING_PIDS+=("$!"); ONERING_URL_LIST+=("http://127.0.0.1:${port}")
        print_info "OneRING server started on GPU ${gpu}, port ${port} (PID: $!)"
    done
    export ONERING_URLS="$(IFS=,; echo "${ONERING_URL_LIST[*]}")"
    for url in "${ONERING_URL_LIST[@]}"; do
        if ! wait_for_server "OneRING ${url##*:}" "${url}/health" 120; then exit 1; fi
    done
    fi

    # -------------------------------------------------------------------------
    # Step 2: Start MolmoSpaces Bridge Server
    # -------------------------------------------------------------------------
    print_step "Step 2/3: Starting MolmoSpaces Bridge Server"
    if [ "${NAVIGATION_BACKEND}" = "astar" ]; then
        print_info "A* ablation selected; skipping MolmoSpaces bridge"
    else

    export MLSPACES_CACHE_DIR="${MLSPACES_CACHE_DIR}"
    export MLSPACES_ASSETS_DIR="${MLSPACES_ASSETS_DIR}"
    export PYTHONPATH="${MOLMOSPACES_ROOT}:${PYTHONPATH:-}"

    conda run --no-capture-output -n mlspaces \
    python "${VECTOR_ROOT}/scripts/molmospaces_rby1_bridge_server.py" \
        --adapter molmo_spaces.bridge.rby1_interactive_adapter:create_adapter \
        --host 127.0.0.1 \
        --port ${MOLMOSPACES_PORT} \
        --log-level INFO \
        > "${MOLMOSPACES_LOG}" 2>&1 &

    MOLMOSPACES_PID=$!
    print_info "MolmoSpaces bridge started (PID: ${MOLMOSPACES_PID})"
    print_info "Log: ${MOLMOSPACES_LOG}"

    # Give bridge time to initialize
    sleep 5
    if ! (echo '{"type":"handshake","client_name":"benchmark-launcher","protocol":1}' | timeout 10 bash -c "cat >/dev/tcp/127.0.0.1/${MOLMOSPACES_PORT}" 2>/dev/null); then
        print_error "MolmoSpaces bridge port ${MOLMOSPACES_PORT} is not accepting connections"
        exit 1

    if ! kill -0 $MOLMOSPACES_PID 2>/dev/null; then
        print_error "MolmoSpaces bridge failed to start"
        print_error "Check log: ${MOLMOSPACES_LOG}"
        exit 1
    fi

    print_success "MolmoSpaces bridge is running"
    fi
    fi

    # -------------------------------------------------------------------------
    # Step 3: Run Benchmark Evaluation
    # -------------------------------------------------------------------------
    print_step "Step 3/3: Running Benchmark Evaluation"

    cd "${INTERACTIVE_BASELINE_ROOT}"

    # The bridge needs the standalone MolmoSpaces checkout, but the benchmark
    # evaluator must import the schema bundled with interactive-baseline.
    # Otherwise the older external package can shadow the bundled package and
    # reject frozen episodes before a policy is even constructed.
    export PYTHONPATH="${INTERACTIVE_BASELINE_ROOT}:${VECTOR_ROOT}:${PYTHONPATH:-}"
    # Use the benchmark checkout's resource location for the evaluator.  The
    # external bridge checkout may carry a stale MLSPACES_ASSETS_DIR pointing
    # at an unavailable mount.
    export MLSPACES_ASSETS_DIR="${BENCHMARK_OUTPUT_DIR}/_benchmark_assets"
    mkdir -p "${MLSPACES_ASSETS_DIR}"
    export MLSPACES_CACHE_DIR="${MLSPACES_CACHE_DIR}"

    export ONERING_URL="${ONERING_URL_LIST[0]:-http://127.0.0.1:7801}"
    export ONERING_TIMEOUT=60
    export ONERING_ENABLED=1
    export MOLMOSPACES_RBY1_HOST="127.0.0.1"
    export MOLMOSPACES_RBY1_PORT="${MOLMOSPACES_PORT}"
    export MUJOCO_GL=egl
    export PYOPENGL_PLATFORM=egl

    # GroundingDINO configuration
    export GROUNDING_DINO_REPO="/media/fishyu/fish-14tb-12/YiFei/GroundingDINO"
    export GROUNDING_DINO_CHECKPOINT="/media/fishyu/fish-14tb-12/YiFei/GroundingDINO/checkpoints/groundingdino_swint_ogc.pth"
    export GROUNDING_DINO_DEVICE="cuda:0"

    print_info "Starting benchmark with ${WORKERS} worker(s)..."
    print_info "This may take several minutes..."

    benchmark_bundle="${BENCHMARK_BUNDLE:-${INTERACTIVE_BASELINE_ROOT}/scripts/InteractiveNav/benchmarks/interactive_nav_v3_procthor10k_val_release_v1_2}"
    prefetch_args=(--benchmark-root "${benchmark_bundle}")
    if [ -n "${EPISODES_PER_DOMAIN}" ]; then
        prefetch_args+=(--episodes-per-domain "${EPISODES_PER_DOMAIN}")
    fi
    print_info "Ensuring selected benchmark scenes are cached..."
    conda run --no-capture-output -n mlspaces \
        python "${VECTOR_ROOT}/scripts/prefetch_benchmark_scenes.py" "${prefetch_args[@]}"

    benchmark_args=(
        --output-dir "${BENCHMARK_OUTPUT_DIR}"
        --policy factory
        --policy-factory scripts.InteractiveNav.evaluation.vector_policy_factory:build_policy
        --policy-kwargs-json '{"enable_llm": false, "skill_mode": "direct", "detection_method": "grounding_dino", "navigation_backend": "'"${NAVIGATION_BACKEND}"'", "onering_enabled": true}'
        --channel-benchmark "${benchmark_bundle}/channel.json.gz"
        --container-benchmark "${benchmark_bundle}/container.json.gz"
        --mixed-benchmark "${benchmark_bundle}/mixed.json.gz"
        --max-steps "${MAX_STEPS}"
        --workers "${WORKERS}"
        "--${RENDER_TOPDOWN}"
    )
    if [ -n "${EPISODES_PER_DOMAIN}" ]; then
        benchmark_args+=(--episodes-per-domain "${EPISODES_PER_DOMAIN}")
    fi
    conda run --no-capture-output -n mlspaces \
    python scripts/InteractiveNav/run_interactive_nav_benchmark_eval.py \
        "${benchmark_args[@]}" \
        | tee "${BENCHMARK_LOG}"

    BENCHMARK_EXIT_CODE=$?

    # -------------------------------------------------------------------------
    # Results
    # -------------------------------------------------------------------------
    print_step "Evaluation Complete"

    if [ $BENCHMARK_EXIT_CODE -eq 0 ]; then
        print_success "Benchmark evaluation completed successfully!"
    else
        print_error "Benchmark evaluation failed with exit code ${BENCHMARK_EXIT_CODE}"
    fi

    print_info "Results directory: ${BENCHMARK_OUTPUT_DIR}"

    if [ -f "${BENCHMARK_OUTPUT_DIR}/summary.json" ]; then
        print_info "Summary:"
        cat "${BENCHMARK_OUTPUT_DIR}/summary.json" | python -m json.tool | grep -E "(sr|success_rate|episode_count)" || true
    fi

    echo ""
    print_info "Logs:"
    print_info "  OneRING logs: ${LOG_DIR}/onering_<port>.log"
    print_info "  MolmoSpaces: ${MOLMOSPACES_LOG}"
    print_info "  Benchmark:   ${BENCHMARK_LOG}"

    echo ""
    print_info "View results:"
    echo "  cd ${BENCHMARK_OUTPUT_DIR}"
    echo "  cat summary.json"
    echo "  cat results.json"

    return $BENCHMARK_EXIT_CODE
}

# ==============================================================================
# Entry Point
# ==============================================================================

main "$@"
