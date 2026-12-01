# Vector OS Nano Benchmark 评测 - 执行步骤

## 📋 执行步骤总结

### 第一步：验证环境

```bash
cd /media/fishyu/fish-14tb-12/YiFei/vector-os-nano
bash scripts/check_prerequisites.sh
```

这会检查：
- ✅ Conda 环境（onering, mlspaces, vector）
- ✅ OneRING checkpoint
- ✅ MolmoSpaces assets
- ✅ GroundingDINO checkpoint
- ✅ GPU 可用性
- ✅ 磁盘空间
- ✅ 端口可用性

### 第二步：快速测试（推荐先运行）

```bash
cd /media/fishyu/fish-14tb-12/YiFei/vector-os-nano
bash scripts/run_benchmark_quick_test.sh
```

**预期**：
- 运行时间：5-10 分钟
- 测试 3 个 episodes（每个 domain 1 个）
- 验证整个流程是否正常

### 第三步：查看测试结果

```bash
# 查找最新的结果目录
ls -lt ~/benchmark_outputs/ | head -5

# 进入结果目录
cd ~/benchmark_outputs/vector_policy_<timestamp>

# 查看汇总
cat summary.json | python -m json.tool | head -30

# 查看详细指标
cat summary.csv
```

### 第四步（可选）：运行完整评测

如果快速测试成功，可以运行完整评测：

```bash
cd /media/fishyu/fish-14tb-12/YiFei/vector-os-nano
bash scripts/run_benchmark_full.sh
```

**注意**：
- 运行时间：24-48 小时
- 总共 3000 episodes
- 使用 8 个并行 worker
- 确保系统稳定和电源充足

---

## 🔧 代码实现清单

我已经创建了以下文件：

### Vector OS Nano 核心模块
```
vector-os-nano/
├── vector_os_nano/evaluation/
│   ├── __init__.py                   ✅ 模块初始化
│   ├── action_converter.py           ✅ 动作格式转换
│   ├── interaction_planner.py        ✅ 交互序列规划
│   ├── benchmark_policy.py           ✅ 核心 Policy 适配器
│   └── policy_factory.py             ✅ Policy 工厂函数
```

### Benchmark 接口
```
interactive-baseline/
└── scripts/InteractiveNav/evaluation/
    └── vector_policy_factory.py      ✅ Benchmark 入口
```

### 启动脚本
```
vector-os-nano/scripts/
├── run_benchmark_evaluation.sh       ✅ 主启动脚本（一键启动）
├── run_benchmark_quick_test.sh       ✅ 快速测试脚本
├── run_benchmark_full.sh             ✅ 完整评测脚本
└── check_prerequisites.sh            ✅ 环境检查脚本
```

### 文档
```
vector-os-nano/
├── BENCHMARK_QUICKSTART.md           ✅ 快速启动指南
└── docs/BENCHMARK_EVALUATION_GUIDE.md ✅ 完整使用文档
```

---

## 🎯 核心工作原理

```
用户运行脚本
    ↓
run_benchmark_evaluation.sh
    ↓
    ├─→ 启动 OneRING Server (conda: onering, GPU 1, Port 7801)
    ├─→ 启动 MolmoSpaces Bridge (conda: mlspaces, Port 8765)
    └─→ 启动 Benchmark (conda: vector)
            ↓
    benchmark evaluator 加载每个 episode
            ↓
    对每个 episode 调用：
        policy = build_policy()  # vector_policy_factory.py
        policy.reset(episode)    # 初始化任务
        循环：
            observation = benchmark.get_observation()  # RGB-D + pose
            action = policy.act(observation)           # Vector 决策
            benchmark.execute(action)                  # 执行动作
            如果完成 → 下一个 episode
            ↓
    VectorBenchmarkPolicy.act():
        if 导航阶段:
            → 调用 OneRING (HTTP → Port 7801)
            → 获取离散动作 (forward/rotate_left/etc)
            → 转换为 benchmark 格式 {action: "base", target: [x,y,yaw]}
        if 交互阶段:
            → 调用 GroundingDINO 检测物体
            → 获取像素坐标
            → 返回 {action: "interact", pixel_xy: [x,y]}
            ↓
    所有 episode 完成
            ↓
    生成 results.json, summary.json, summary.csv
            ↓
    自动停止所有后台服务
```

---

## 📊 预期输出

### 快速测试输出示例

```json
{
  "sr": 0.333,
  "nav_sr": 0.333,
  "interaction_conditioned_sr": 0.333,
  "episode_count": 3,
  "scoring_eligible_episode_count": 3,
  "domain_summary": {
    "channel": {
      "episode_count": 1,
      "sr": 0.0
    },
    "container": {
      "episode_count": 1,
      "sr": 1.0
    },
    "mixed": {
      "episode_count": 1,
      "sr": 0.0
    }
  }
}
```

---

## 🐛 常见问题快速修复

### 问题 1：OneRING 启动失败
```bash
# 查看日志
tail -f ~/benchmark_outputs/vector_policy_*/logs/onering.log

# 常见原因：CUDA OOM
# 解决：减少序列长度或使用更大的 GPU
```

### 问题 2：MolmoSpaces 连接失败
```bash
# 检查进程
ps aux | grep molmospaces_rby1_bridge

# 检查端口
netstat -tuln | grep 8765

# 重启 bridge
pkill -f molmospaces_rby1_bridge_server
# 然后重新运行脚本
```

### 问题 3：找不到 GroundingDINO checkpoint
```bash
# 下载 checkpoint
cd /media/fishyu/fish-14tb-12/YiFei/GroundingDINO
mkdir -p checkpoints
wget -P checkpoints/ https://github.com/IDEA-Research/GroundingDINO/releases/download/v0.1.0-alpha/groundingdino_swint_ogc.pth
```

---

## 📞 下一步

1. **运行环境检查**
   ```bash
   bash scripts/check_prerequisites.sh
   ```

2. **运行快速测试**
   ```bash
   bash scripts/run_benchmark_quick_test.sh
   ```

3. **如果测试成功**
   - 查看结果，确认 policy 工作正常
   - 根据需要调整参数
   - 运行更大规模的评测

4. **如果测试失败**
   - 查看日志文件找出问题
   - 参考 `BENCHMARK_EVALUATION_GUIDE.md` 排查
   - 可以手动分步启动各个组件进行调试

---

## ✅ 实现完成

所有代码已经实现并就位，你现在可以：

1. 运行 `bash scripts/check_prerequisites.sh` 检查环境
2. 运行 `bash scripts/run_benchmark_quick_test.sh` 进行快速测试
3. 如果一切正常，运行 `bash scripts/run_benchmark_full.sh` 进行完整评测

祝评测顺利！如有问题，请查看日志文件或参考完整文档。
