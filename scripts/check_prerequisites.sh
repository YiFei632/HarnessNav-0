#!/bin/bash
# Pre-flight check script - verify all prerequisites before running benchmark

set -e

echo "════════════════════════════════════════════════════════════════════════"
echo "  Vector OS Nano Benchmark - Pre-flight Check"
echo "════════════════════════════════════════════════════════════════════════"
echo ""

SUCCESS_COUNT=0
TOTAL_CHECKS=16

check_pass() {
    echo "✓ $1"
    SUCCESS_COUNT=$((SUCCESS_COUNT + 1))
}

check_fail() {
    echo "✗ $1"
    echo "  → $2"
}

# Check 1: Conda
echo "[1/10] Checking conda..."
if command -v conda &> /dev/null; then
    check_pass "Conda found: $(conda --version)"
else
    check_fail "Conda not found" "Install Miniconda/Anaconda"
    exit 1
fi

# Check 2-4: Conda environments
echo "[2/10] Checking conda environment: ring..."
if conda env list | grep -q "^ring "; then
    check_pass "Conda environment 'ring' exists"
else
    check_fail "Conda environment 'ring' not found" "Create it first"
fi

echo "[3/10] Checking conda environment: mlspaces..."
if conda env list | grep -q "^mlspaces "; then
    check_pass "Conda environment 'mlspaces' exists"
else
    check_fail "Conda environment 'mlspaces' not found" "Create it first"
fi

echo "[4/10] Checking conda environment: vector..."
if conda env list | grep -q "^vector "; then
    check_pass "Conda environment 'vector' exists"
else
    check_fail "Conda environment 'vector' not found" "Create it first"
fi

# Check 5: OneRING checkpoint
echo "[5/10] Checking OneRING checkpoint..."
ONERING_CHECKPOINT="/media/fishyu/fish-14tb-12/YiFei/OneRING/checkpoints/OneRING/ring_model_step_40356421.ckpt"
if [ -f "$ONERING_CHECKPOINT" ]; then
    check_pass "OneRING checkpoint found"
else
    check_fail "OneRING checkpoint not found" "Path: $ONERING_CHECKPOINT"
fi

# Check 6: MolmoSpaces assets
echo "[6/10] Checking MolmoSpaces assets..."
MLSPACES_ASSETS="/media/fishyu/fish-14tb-12/YiFei/molmospaces/molmo-spaces-resources"
if [ -d "$MLSPACES_ASSETS" ]; then
    check_pass "MolmoSpaces assets found"
else
    check_fail "MolmoSpaces assets not found" "Path: $MLSPACES_ASSETS"
fi

# Check 7: GroundingDINO
echo "[7/10] Checking GroundingDINO..."
GDINO_CHECKPOINT="/media/fishyu/fish-14tb-12/YiFei/GroundingDINO/checkpoints/groundingdino_swint_ogc.pth"
if [ -f "$GDINO_CHECKPOINT" ]; then
    check_pass "GroundingDINO checkpoint found"
else
    check_fail "GroundingDINO checkpoint not found" "Path: $GDINO_CHECKPOINT"
fi

echo "[8/15] Checking GroundingDINO Python dependencies in mlspaces..."
if PYTHONPATH="/media/fishyu/fish-14tb-12/YiFei/GroundingDINO:${PYTHONPATH:-}" conda run --no-capture-output -n mlspaces python -c 'from transformers import BertModel; assert hasattr(BertModel, "get_extended_attention_mask"); from groundingdino.util.inference import predict' >/dev/null 2>&1; then
    check_pass "GroundingDINO inference imports work in environment 'mlspaces'"
else
    check_fail "GroundingDINO inference imports failed" "Install supervision, transformers, addict, yapf and pycocotools in mlspaces"
fi

# Check 8: GPU
echo "[8/10] Checking GPU..."
if command -v nvidia-smi &> /dev/null; then
    GPU_COUNT=$(nvidia-smi --query-gpu=name --format=csv,noheader | wc -l)
    GPU_MEMORY=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader | head -1)
    check_pass "GPU found: $GPU_COUNT GPU(s), Memory: $GPU_MEMORY"
else
    check_fail "nvidia-smi not found" "GPU required for evaluation"
fi

# Check 9-10: benchmark Python dependencies
echo "[9/15] Checking MuJoCo in conda environment: mlspaces..."
if conda run --no-capture-output -n mlspaces python -c 'import mujoco' >/dev/null 2>&1; then
    check_pass "MuJoCo import works in environment 'mlspaces'"
else
    check_fail "MuJoCo is unavailable in environment 'mlspaces'" "Install with: conda run -n mlspaces python -m pip install 'mujoco~=3.5.0'"
fi

echo "[10/15] Checking scikit-image in conda environment: mlspaces..."
if conda run --no-capture-output -n mlspaces python -c 'import skimage' >/dev/null 2>&1; then
    check_pass "scikit-image import works in environment 'mlspaces'"
else
    check_fail "scikit-image is unavailable in environment 'mlspaces'" "Install with: conda run -n mlspaces python -m pip install scikit-image"
fi

echo "[11/15] Checking lxml in conda environment: mlspaces..."
if conda run --no-capture-output -n mlspaces python -c 'import lxml' >/dev/null 2>&1; then
    check_pass "lxml import works in environment 'mlspaces'"
else
    check_fail "lxml is unavailable in environment 'mlspaces'" "Install with: conda run -n mlspaces python -m pip install lxml"
fi
echo "[12/15] Checking gymnasium in conda environment: mlspaces..."
if conda run --no-capture-output -n mlspaces python -c 'import gymnasium' >/dev/null 2>&1; then
    check_pass "gymnasium import works in environment 'mlspaces'"
else
    check_fail "gymnasium is unavailable in environment 'mlspaces'" "Install with: conda run -n mlspaces python -m pip install gymnasium"
fi

# Check 11: Disk space
echo "[13/15] Checking disk space..."
REQUIRED_GB=50
AVAILABLE_GB=$(df -BG "/media/fishyu/fish-14tb-12" | awk 'NR==2 {print $4}' | sed 's/G//')
if [ "$AVAILABLE_GB" -gt "$REQUIRED_GB" ]; then
    check_pass "Disk space: ${AVAILABLE_GB}GB available on /media/fishyu/fish-14tb-12 (need ${REQUIRED_GB}GB)"
else
    check_fail "Insufficient disk space" "${AVAILABLE_GB}GB available, need ${REQUIRED_GB}GB"
fi

# Check 11-12: Port availability
echo "[11/12] Checking port availability..."
if ! netstat -tuln 2>/dev/null | grep -q ":7801 "; then
    check_pass "Port 7801 (OneRING) available"
else
    check_fail "Port 7801 already in use" "Another OneRING instance running?"
fi

MOLMOSPACES_PORT="${MOLMOSPACES_PORT:-8766}"
if ! netstat -tuln 2>/dev/null | grep -q ":${MOLMOSPACES_PORT} "; then
    check_pass "Port ${MOLMOSPACES_PORT} (MolmoSpaces) available"
else
    echo "  ℹ Port ${MOLMOSPACES_PORT} in use, you can change it with: export MOLMOSPACES_PORT=<other_port>"
fi

# Summary
echo ""
echo "════════════════════════════════════════════════════════════════════════"
echo "  Pre-flight Check Complete: $SUCCESS_COUNT/$TOTAL_CHECKS passed"
echo "════════════════════════════════════════════════════════════════════════"

if [ $SUCCESS_COUNT -eq $TOTAL_CHECKS ]; then
    echo ""
    echo "✓ All checks passed! Ready to run benchmark evaluation."
    echo ""
    echo "Quick test:"
    echo "  bash scripts/run_benchmark_quick_test.sh"
    echo ""
    echo "Full evaluation:"
    echo "  bash scripts/run_benchmark_full.sh"
    exit 0
else
    echo ""
    echo "✗ Some checks failed. Please fix the issues above before running."
    exit 1
fi
