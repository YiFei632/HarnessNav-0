# 配置修正完成总结

## ✅ 已完成的修正

根据你的要求，我已经修正了以下配置问题：

### 1. Conda 环境名称：`onering` → `ring`

**修改的文件：**
- `scripts/run_benchmark_evaluation.sh` - 启动脚本中的环境名
- `scripts/check_prerequisites.sh` - 环境检查脚本

**修改内容：**
```bash
# 原来：conda run -n onering
# 现在：conda run -n ring
```

### 2. MolmoSpaces 端口：`8765` → `8766`

**修改的文件：**
- `scripts/run_benchmark_evaluation.sh` - 默认端口配置
- `scripts/check_prerequisites.sh` - 端口检查
- `vector_os_nano/evaluation/benchmark_policy.py` - Policy 默认端口

**修改内容：**
```bash
# 默认端口改为 8766
MOLMOSPACES_PORT="${MOLMOSPACES_PORT:-8766}"

# 支持通过环境变量自定义
export MOLMOSPACES_PORT=9000
```

### 3. 输出目录：`~/benchmark_outputs/` → `/media/fishyu/fish-14tb-12/benchmark_outputs/`

**修改的文件：**
- `scripts/run_benchmark_evaluation.sh` - 输出目录配置

**修改内容：**
```bash
# 原来：BENCHMARK_OUTPUT_DIR="${HOME}/benchmark_outputs/..."
# 现在：BENCHMARK_OUTPUT_DIR="/media/fishyu/fish-14tb-12/benchmark_outputs/..."
```

### 4. 磁盘空间检查：检查大容量存储分区

**修改的文件：**
- `scripts/check_prerequisites.sh` - 磁盘空间检查

**修改内容：**
```bash
# 原来：df -BG "$HOME"
# 现在：df -BG "/media/fishyu/fish-14tb-12"
```

---

## 🔧 当前配置

### Conda 环境
- ✅ **ring** - OneRING 模型服务器
- ✅ **mlspaces** - MolmoSpaces 仿真环境
- ✅ **vector** - Vector OS Nano + Benchmark

### 端口配置
- ✅ OneRING: **7801**
- ✅ MolmoSpaces: **8766** (可自定义)

### 存储配置
- ✅ 输出目录: `/media/fishyu/fish-14tb-12/benchmark_outputs/`
- ✅ 磁盘检查: `/media/fishyu/fish-14tb-12/` 分区

---

## 📝 使用说明

### 如果端口 8766 仍被占用

你可以通过环境变量自定义端口：

```bash
# 方法 1：临时设置
export MOLMOSPACES_PORT=9000
bash scripts/run_benchmark_quick_test.sh

# 方法 2：单次运行
MOLMOSPACES_PORT=9000 bash scripts/run_benchmark_quick_test.sh

# 方法 3：永久设置（添加到 ~/.bashrc）
echo "export MOLMOSPACES_PORT=9000" >> ~/.bashrc
source ~/.bashrc
```

### 验证配置

```bash
cd /media/fishyu/fish-14tb-12/YiFei/vector-os-nano

# 1. 查看配置说明
bash scripts/show_config_changes.sh

# 2. 运行环境检查
bash scripts/check_prerequisites.sh

# 3. 如果检查通过，运行快速测试
bash scripts/run_benchmark_quick_test.sh
```

---

## 📂 文件修改清单

```
修改的文件（共 5 个）：
├── scripts/run_benchmark_evaluation.sh      (主启动脚本)
│   ├── conda env: onering → ring
│   ├── 端口: 8765 → 8766
│   └── 输出: ~/... → /media/.../
│
├── scripts/check_prerequisites.sh            (环境检查)
│   ├── conda env: onering → ring
│   ├── 端口检查: 8765 → 8766 (可变)
│   └── 磁盘检查: $HOME → /media/.../
│
├── vector_os_nano/evaluation/benchmark_policy.py (Policy)
│   └── 默认端口: 8765 → 8766
│
├── docs/BENCHMARK_EVALUATION_GUIDE.md        (文档更新)
│   └── 所有示例代码已更新
│
└── BENCHMARK_QUICKSTART.md                   (快速指南)
    └── 环境和端口说明已更新

新增文件（共 2 个）：
├── scripts/show_config_changes.sh            (配置说明脚本)
└── CONFIGURATION_NOTES.txt                   (配置笔记)
```

---

## ✅ 下一步

现在所有配置都已修正，你可以：

1. **运行环境检查**
   ```bash
   cd /media/fishyu/fish-14tb-12/YiFei/vector-os-nano
   bash scripts/check_prerequisites.sh
   ```

2. **运行快速测试**
   ```bash
   bash scripts/run_benchmark_quick_test.sh
   ```

3. **查看结果**
   ```bash
   ls -lt /media/fishyu/fish-14tb-12/benchmark_outputs/
   ```

---

## 🆘 如果还有问题

### 端口仍被占用
```bash
# 查看占用端口的进程
sudo lsof -i :8766

# 停止占用端口的进程
sudo kill -9 <PID>

# 或使用其他端口
export MOLMOSPACES_PORT=9000
```

### Conda 环境问题
```bash
# 确认环境存在
conda env list

# 如果需要激活环境测试
conda activate ring
python --version
conda deactivate
```

### 磁盘空间问题
```bash
# 检查可用空间
df -h /media/fishyu/fish-14tb-12

# 清理旧的输出
rm -rf /media/fishyu/fish-14tb-12/benchmark_outputs/old_*
```

所有配置修正已完成！🎉
