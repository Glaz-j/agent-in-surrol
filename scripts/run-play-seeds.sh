#!/usr/bin/env bash
# 补满 seed：10 个任务 × 10 seeds = 100 局（seed 0 已有 8 局）。
#
# 两个批次：
#   1. 单臂 4 + ECM 运动 2 + 跟踪 2，seeds 1-9，600 s（单局 20-170 s，够用）
#   2. 双臂 2，seeds 0-9，1200 s（单局 400-600 s，600 s 会截断）
#
# 一局一子进程；--jobs 2 并行（4 核机器，PyBullet 每进程独立）。
set -u

cd "$(dirname "$0")/.."
REPO=$(pwd)
export PYTHONPATH="$REPO:$REPO/resources/external/PyRUA-Lean-main/src"
PY="$REPO/envs/surrol-py311/bin/python"

echo "=== batch 1/2: 8 个任务 × seeds 1-9，600 s ===" | tee -a experiment.log
"$PY" -m repro.code_as_action.play_suite \
    --tasks NeedleReach NeedlePick GauzeRetrieve PegTransfer \
            ECMReach MisOrient StaticTrack ActiveTrack \
    --seeds 1-9 --budget-s 600 --timeout-s 900 --jobs 2 --resume \
    --out runs/play 2>&1 | tee -a experiment.log

echo "=== batch 2/2: 双臂 × seeds 0-9，1200 s ===" | tee -a experiment.log
"$PY" -m repro.code_as_action.play_suite \
    --tasks NeedleRegrasp BiPegTransfer \
    --seeds 0-9 --budget-s 1200 --timeout-s 1800 --jobs 2 --resume \
    --out runs/play 2>&1 | tee -a experiment.log

echo "=== 全部完成，重建汇总 ===" | tee -a experiment.log
"$PY" -m repro.code_as_action.play_suite --summary-only --out runs/play 2>&1 | tee -a experiment.log