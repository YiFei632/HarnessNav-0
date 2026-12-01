#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Vector Robotics

################################################################################
# 配置修正说明
################################################################################

echo "════════════════════════════════════════════════════════════════════════"
echo "  Vector OS Nano Benchmark - 已应用的配置修正"
echo "════════════════════════════════════════════════════════════════════════"
echo ""

cat << 'EOF'
✅ 已修正的配置项：
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. Conda 环境名称修正
   原配置: onering
   新配置: ring ✓
   影响文件:
   - scripts/run_benchmark_evaluation.sh
   - scripts/check_prerequisites.sh

2. MolmoSpaces 端口修正
   原配置: 8765（被占用）
   新配置: 8766（可通过环境变量自定义）✓
   影响文件:
   - scripts/run_benchmark_evaluation.sh
   - scripts/check_prerequisites.sh
   - vector_os_nano/evaluation/benchmark_policy.py

3. 输出目录修正
   原配置: ~/benchmark_outputs/
   新配置: /media/fishyu/fish-14tb-12/benchmark_outputs/ ✓
   影响文件:
   - scripts/run_benchmark_evaluation.sh

4. 磁盘空间检查修正
   原配置: 检查 $HOME 分区
   新配置: 检查 /media/fishyu/fish-14tb-12 分区 ✓
   影响文件:
   - scripts/check_prerequisites.sh

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

现在可以使用的配置：
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Conda 环境：
  - ring       (OneRING 模型)
  - mlspaces   (MolmoSpaces 仿真)
  - vector     (Vector OS Nano)

端口配置：
  - OneRING:     7801
  - MolmoSpaces: 8766 (默认，可自定义)

输出目录：
  - /media/fishyu/fish-14tb-12/benchmark_outputs/

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

自定义端口（如果 8766 仍被占用）：
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

方法 1: 设置环境变量
export MOLMOSPACES_PORT=9000
bash scripts/run_benchmark_quick_test.sh

方法 2: 直接传递
MOLMOSPACES_PORT=9000 bash scripts/run_benchmark_quick_test.sh

方法 3: 永久设置（添加到 ~/.bashrc）
echo "export MOLMOSPACES_PORT=9000" >> ~/.bashrc
source ~/.bashrc

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

验证配置：
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. 检查 conda 环境是否存在
   conda env list | grep -E "(ring|mlspaces|vector)"

2. 检查端口是否可用
   netstat -tuln | grep -E "(7801|8766)"

3. 检查磁盘空间
   df -h /media/fishyu/fish-14tb-12

4. 运行完整检查
   bash scripts/check_prerequisites.sh

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

下一步：
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. 运行环境检查：
   cd /media/fishyu/fish-14tb-12/YiFei/vector-os-nano
   bash scripts/check_prerequisites.sh

2. 如果检查通过，运行快速测试：
   bash scripts/run_benchmark_quick_test.sh

3. 查看测试结果：
   ls -lt /media/fishyu/fish-14tb-12/benchmark_outputs/

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

EOF

echo "════════════════════════════════════════════════════════════════════════"
