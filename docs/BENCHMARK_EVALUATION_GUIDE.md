# Vector OS Nano Benchmark Evaluation Guide

## 概述

本指南说明如何将 Vector OS Nano 作为外部 Policy 接入 InteractiveNav V3 benchmark 进行评测。

## 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                  Benchmark Evaluator                         │
│              (interactive-baseline, mlspaces env)            │
└─────────────┬───────────────────────────────────────────────┘
              │
              ├─ PolicyObservation (RGB-D + Pose)
              │
              ▼
┌─────────────────────────────────────────────────────────────┐
│           VectorBenchmarkPolicy Adapter                      │
│                  (vector env)                                │
│  ┌─────────────────────────────────────────────────────────┐│
│  │         Vector OS Nano Agent                            ││
│  │  • OneRINGNavigationSkill                               ││
│  │  • GroundingDINODetectSkill                             ││
│  │  • RBY1 Interaction Skills                              ││
│  └─────────────────────────────────────────────────────────┘│
└──────┬───────────────────────────────────┬──────────────────┘
       │                                   │
       ▼                                   ▼
┌──────────────────┐           ┌─────────────────────┐
│  OneRING Server  │           │ MolmoSpaces Bridge  │
│  (onering env)   │           │   (mlspaces env)    │
│  Port: 7801      │           │   Port: 8765        │
└──────────────────┘           └─────────────────────┘
```

## 环境要求

### Conda 环境

需要三个独立的 conda 环境：

1. **ring** - OneRING 模型服务器
2. **mlspaces** - MolmoSpaces 仿真环境
3. **vector** - Vector OS Nano 和 benchmark 评测

### 验证环境

```bash
# 检查 conda 环境
conda env list | grep -E "(ring|mlspaces|vector)"

# 应该看到：
# ring                     /path/to/conda/envs/ring
# mlspaces                 /path/to/conda/envs/mlspaces
# vector                   /path/to/conda/envs/vector
```

### 端口配置

默认端口：
- OneRING: 7801
- MolmoSpaces: 8766

如果端口被占用，可以自定义：
```bash
export MOLMOSPACES_PORT=9000
bash scripts/run_benchmark_evaluation.sh
```

## 快速开始

### 方式 1：一键启动脚本（推荐）

#### 快速测试（1 episode/domain，约 5-10 分钟）

```bash
cd /media/fishyu/fish-14tb-12/YiFei/vector-os-nano
bash scripts/run_benchmark_quick_test.sh
```

这个脚本会：
1. 自动启动 OneRING 服务器（后台）
2. 自动启动 MolmoSpaces Bridge（后台）
3. 运行 benchmark 评测（3 episodes 总计）
4. 评测完成后自动清理所有进程

#### 完整评测（3000 episodes，约 24-48 小时）

```bash
cd /media/fishyu/fish-14tb-12/YiFei/vector-os-nano
bash scripts/run_benchmark_full.sh
```

### 方式 2：手动启动（用于调试）

如果需要单独控制每个组件，可以手动启动：

#### 终端 1：启动 OneRING 服务器

```bash
cd /media/fishyu/fish-14tb-12/YiFei/vector-os-nano

CUDA_VISIBLE_DEVICES=1 \
MPLCONFIGDIR=/tmp/matplotlib-onering \
conda run --no-capture-output -n ring \
python scripts/onering_model_server.py \
  --repository /media/fishyu/fish-14tb-12/YiFei/OneRING \
  --checkpoint /media/fishyu/fish-14tb-12/YiFei/OneRING/checkpoints/OneRING/ring_model_step_40356421.ckpt \
  --siglip-dir /media/fishyu/fish-14tb-12/YiFei/OneRING/checkpoints/SigLIP \
  --debug-dir /media/fishyu/fish-14tb-12/YiFei/OneRING_Debug \
  --device cuda:0 \
  --max-seq-len 128 \
  --max-steps 80 \
  --host 127.0.0.1 \
  --port 7801
```

验证 OneRING：
```bash
curl -s http://127.0.0.1:7801/health
# 应该返回: {"ok": true, "loaded": true, "model": "onering"}
```

#### 终端 2：启动 MolmoSpaces Bridge

```bash
cd /media/fishyu/fish-14tb-12/YiFei/molmospaces

export MLSPACES_CACHE_DIR=~/.cache/molmo-spaces-resources
export MLSPACES_ASSETS_DIR=/media/fishyu/fish-14tb-12/YiFei/molmospaces/molmo-spaces-resources
export PYTHONPATH=/media/fishyu/fish-14tb-12/YiFei/molmospaces

conda run --no-capture-output -n mlspaces \
python /media/fishyu/fish-14tb-12/YiFei/vector-os-nano/scripts/molmospaces_rby1_bridge_server.py \
  --adapter molmo_spaces.bridge.rby1_interactive_adapter:create_adapter \
  --host 127.0.0.1 \
  --port 8766 \
  --log-level INFO
```

#### 终端 3：运行 Benchmark

```bash
cd /media/fishyu/fish-14tb-12/YiFei/interactive-baseline

# 设置环境变量
export ONERING_URL=http://127.0.0.1:7801
export ONERING_TIMEOUT=60
export ONERING_ENABLED=1
export MOLMOSPACES_RBY1_HOST=127.0.0.1
export MOLMOSPACES_RBY1_PORT=8766
export MUJOCO_GL=egl
export PYOPENGL_PLATFORM=egl

# GroundingDINO 配置
export GROUNDING_DINO_REPO=/media/fishyu/fish-14tb-12/YiFei/GroundingDINO
export GROUNDING_DINO_CHECKPOINT=/media/fishyu/fish-14tb-12/YiFei/GroundingDINO/checkpoints/groundingdino_swint_ogc.pth
export GROUNDING_DINO_DEVICE=cuda:0

# 运行快速测试
conda run --no-capture-output -n vector \
python scripts/InteractiveNav/run_interactive_nav_benchmark_eval.py \
  --output-dir ~/benchmark_outputs/vector_test_$(date +%Y%m%d_%H%M%S) \
  --policy factory \
  --policy-factory scripts.InteractiveNav.evaluation.vector_policy_factory:build_policy \
  --policy-kwargs-json '{"enable_llm": false, "skill_mode": "direct", "detection_method": "grounding_dino"}' \
  --episodes-per-domain 1 \
  --max-steps 50 \
  --workers 1 \
  --no-render-topdown
```

## 配置参数

### Policy 配置（通过 --policy-kwargs-json）

```json
{
  "enable_llm": false,              // 是否使用 LLM 规划（建议 false）
  "skill_mode": "direct",           // 技能模式：direct | vgg | hybrid
  "detection_method": "grounding_dino",  // 检测方法：grounding_dino | state | center
  "onering_endpoint": "http://127.0.0.1:7801",  // OneRING 地址
  "molmospaces_host": "127.0.0.1",  // MolmoSpaces 地址
  "molmospaces_port": 8765,
  "max_navigation_steps": 400,      // 导航阶段最大步数
  "step_size": 0.25,                // 前进步长（米）
  "rotation_deg": 30.0              // 旋转角度（度）
}
```

### Benchmark 配置

- `--episodes-per-domain N`：每个 domain 运行 N 个 episode
- `--max-episodes N`：总共运行 N 个 episode
- `--max-steps N`：每个 episode 最大步数（默认 500）
- `--workers N`：并行 worker 数量（推荐 1-8）
- `--render-topdown` / `--no-render-topdown`：是否生成俯视图
- `--resume`：断点续跑

## 输出结果

### 目录结构

```
~/benchmark_outputs/vector_policy_YYYYMMDD_HHMMSS/
├── logs/
│   ├── onering.log          # OneRING 服务器日志
│   ├── molmospaces.log      # MolmoSpaces bridge 日志
│   └── benchmark.log        # Benchmark 评测日志
├── channel/                 # Channel domain 结果
│   ├── episode_0000/
│   │   ├── episode_result.json
│   │   ├── episode_topdown.png
│   │   └── ...
│   └── ...
├── container/               # Container domain 结果
├── mixed/                   # Mixed domain 结果
├── run_manifest.json        # 运行配置清单
├── results.json             # 完整结果（每个 episode 一行）
├── summary.json             # 汇总统计
├── summary.csv              # 汇总表格
├── progress.json            # 实时进度
└── progress.log             # 进度日志
```

### 查看结果

```bash
# 查看汇总统计
cat summary.json | python -m json.tool

# 关键指标
cat summary.json | jq '{
  sr: .sr,
  nav_sr: .nav_sr,
  interaction_conditioned_sr: .interaction_conditioned_sr,
  episode_count: .episode_count,
  channel_sr: .domain_summary.channel.sr,
  container_sr: .domain_summary.container.sr,
  mixed_sr: .domain_summary.mixed.sr
}'

# 查看 CSV 表格
cat summary.csv
```

## 常见问题

### 1. OneRING 服务器启动失败

**错误**：`CUDA out of memory`

**解决**：
```bash
# 减少 OneRING 的序列长度
--max-seq-len 64 --max-steps 40
```

### 2. MolmoSpaces Bridge 连接失败

**错误**：`Connection refused on port 8765`

**检查**：
```bash
# 确认 bridge 正在运行
netstat -tuln | grep 8765

# 查看 bridge 日志
tail -f ~/benchmark_outputs/.../logs/molmospaces.log
```

### 3. GroundingDINO 检测失败

**错误**：`GroundingDINO checkpoint not found`

**解决**：
```bash
# 检查路径
ls $GROUNDING_DINO_CHECKPOINT

# 如果没有，需要下载
cd /media/fishyu/fish-14tb-12/YiFei/GroundingDINO
mkdir -p checkpoints
wget -P checkpoints/ https://github.com/IDEA-Research/GroundingDINO/releases/download/v0.1.0-alpha/groundingdino_swint_ogc.pth
```

### 4. Benchmark 卡住不动

**可能原因**：
1. MuJoCo 渲染问题
2. OneRING 超时
3. Worker 进程死锁

**解决**：
```bash
# 检查进程
ps aux | grep -E "(onering|molmospaces|benchmark)"

# 检查 GPU 使用
nvidia-smi

# 重启所有服务
pkill -f onering_model_server
pkill -f molmospaces_rby1_bridge_server
```

### 5. 多 Worker 冲突

**错误**：多个 worker 同时访问相同的文件

**解决**：
- 确保使用 `--workers` 而不是手动启动多个进程
- Benchmark 会自动为每个 worker 分配独立的场景镜像

## 调试技巧

### 1. 单步调试

```bash
# 运行单个 episode，不渲染
--episodes-per-domain 1 --max-steps 10 --no-render-topdown
```

### 2. 查看 OneRING 输入

OneRING 的实时输入会保存到：
```bash
# 查看最新的输入图像
open /media/fishyu/fish-14tb-12/YiFei/OneRING_Debug/latest_navigation.png
open /media/fishyu/fish-14tb-12/YiFei/OneRING_Debug/latest_manipulation.png

# 查看元数据
cat /media/fishyu/fish-14tb-12/YiFei/OneRING_Debug/latest.json | python -m json.tool
```

### 3. 查看实时调试界面

访问：http://127.0.0.1:7801/debug

会显示：
- 当前导航相机输入
- 当前操作相机输入
- 当前指令
- 最新动作

### 4. 启用详细日志

在一键脚本中设置：
```bash
export VECTOR_LOG_LEVEL=DEBUG
```

或在手动运行时：
```python
--policy-kwargs-json '{"log_level": "DEBUG", ...}'
```

## 性能预期

### 快速测试（3 episodes）
- 时间：5-10 分钟
- 用途：验证流程是否正常

### 小规模测试（30 episodes，每个 domain 10 个）
- 时间：1-2 小时
- 用途：验证 policy 基本性能

### 完整评测（3000 episodes）
- 时间：24-48 小时（取决于 worker 数量）
- 用途：正式 benchmark 评分

### 资源占用

- OneRING：~8GB GPU 内存
- GroundingDINO：~4GB GPU 内存
- MolmoSpaces：~2GB GPU 内存
- 总计：~16GB GPU 内存（建议使用 RTX 3090 或更高）

## 下一步

评测完成后：

1. **分析结果**
   ```bash
   cd ~/benchmark_outputs/vector_policy_YYYYMMDD_HHMMSS
   jupyter notebook  # 使用 Jupyter 分析 results.json
   ```

2. **优化 Policy**
   - 调整 OneRING 步长和旋转角度
   - 改进物体检测策略
   - 优化交互序列规划

3. **对比基线**
   - 运行 `--policy scripted_oracle` 查看上限
   - 对比其他 navigation 方法

4. **提交结果**
   - 整理 `summary.json` 和 `run_manifest.json`
   - 生成可视化报告

## 联系支持

如有问题，请检查：
1. 日志文件：`~/benchmark_outputs/.../logs/`
2. Vector 文档：`/media/fishyu/fish-14tb-12/YiFei/vector-os-nano/docs/`
3. Benchmark 协议：`/media/fishyu/fish-14tb-12/YiFei/interactive-baseline/scripts/InteractiveNav/evaluation/evaluation_protocol.md`
