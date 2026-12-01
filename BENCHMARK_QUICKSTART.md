# Vector OS Nano Benchmark 评测 - 快速启动指南

## 一键启动（推荐）

### 快速测试（3 episodes，~5分钟）

```bash
cd /media/fishyu/fish-14tb-12/YiFei/vector-os-nano
bash scripts/run_benchmark_quick_test.sh
```

### 完整评测（3000 episodes，~24-48小时）

```bash
cd /media/fishyu/fish-14tb-12/YiFei/vector-os-nano
bash scripts/run_benchmark_full.sh
```

## 自定义运行

```bash
cd /media/fishyu/fish-14tb-12/YiFei/vector-os-nano

# 设置参数
export EPISODES_PER_DOMAIN=10  # 每个 domain 10 个 episode
export WORKERS=4               # 4 个并行 worker
export MAX_STEPS=500          # 每个 episode 最大 500 步
export RENDER_TOPDOWN="render-topdown"  # 生成俯视图

# 运行
bash scripts/run_benchmark_evaluation.sh
```

## 脚本功能

这个一键脚本会自动：

1. ✅ 启动 OneRING 模型服务器（后台，GPU 1）
2. ✅ 启动 MolmoSpaces Bridge 服务器（后台）
3. ✅ 运行 Benchmark 评测
4. ✅ 评测完成后自动停止所有服务
5. ✅ 生成完整的结果报告

## 查看结果

评测完成后，结果保存在：
```bash
~/benchmark_outputs/vector_policy_<timestamp>/
```

查看汇总：
```bash
cd ~/benchmark_outputs/vector_policy_<timestamp>
cat summary.json | python -m json.tool
```

关键指标：
- `sr`: 导航成功率
- `interaction_conditioned_sr`: 交互条件成功率
- `domain_summary`: 各 domain 的详细统计

## 环境要求

需要三个 conda 环境：
- `ring` - OneRING 模型
- `mlspaces` - MolmoSpaces 仿真
- `vector` - Vector OS Nano

验证：
```bash
conda env list | grep -E "(ring|mlspaces|vector)"
```

## 端口配置

默认端口：
- OneRING: 7801
- MolmoSpaces: 8766（如果 8765 被占用）

如需自定义：
```bash
export MOLMOSPACES_PORT=9000  # 使用其他端口
bash scripts/run_benchmark_quick_test.sh
```

## 日志位置

所有日志保存在：
```bash
~/benchmark_outputs/vector_policy_<timestamp>/logs/
  ├── onering.log      # OneRING 服务器
  ├── molmospaces.log  # MolmoSpaces bridge
  └── benchmark.log    # Benchmark 主进程
```

## 故障排查

### 脚本失败

查看日志：
```bash
tail -f ~/benchmark_outputs/vector_policy_*/logs/*.log
```

### 手动清理

如果脚本中断，手动清理进程：
```bash
pkill -f onering_model_server
pkill -f molmospaces_rby1_bridge_server
```

### 检查服务状态

```bash
# 检查 OneRING
curl http://127.0.0.1:7801/health

# 检查端口占用
netstat -tuln | grep -E "(7801|8765)"
```

## 完整文档

详细文档请查看：
```bash
cat /media/fishyu/fish-14tb-12/YiFei/vector-os-nano/docs/BENCHMARK_EVALUATION_GUIDE.md
```
