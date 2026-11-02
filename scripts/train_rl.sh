#!/usr/bin/env bash
# 在 CPU 上做小规模 SAC + HER 训练（SurRoL 单任务）。
#
# 用法：
#   bash scripts/train_rl.sh <TASK> [steps] [eval_episodes] [out_dir]
# 例子：
#   bash scripts/train_rl.sh NeedleReach 30000 30
#   bash scripts/train_rl.sh ECMReach    25000 30
#
# 超参数选择依据（详见 summary.md 第 9 节）：
#   --ent-coef 0.1       稀疏奖励下 SAC 的 auto 熵调节会迅速坍缩到 ~0.01，
#                        策略随即停止探索、训练全程 0 成功；固定 0.1 可避免。
#   --learning-starts 5000  先攒 5000 步随机探索样本再开始梯度更新，
#                        避免 replay buffer 里几乎全是"没动过"的转移。
#   --n-sampled-goal 8   HER future 策略下每个真实转移重放出 8 个虚拟目标。
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="${ROOT}/envs/surrol-py311/bin/python"

TASK="${1:?用法: bash scripts/train_rl.sh <TASK> [steps] [eval_episodes]}"
STEPS="${2:-30000}"
EVAL_EPS="${3:-30}"
OUT_DIR="${4:-results/rl}"

cd "${ROOT}"
mkdir -p "${OUT_DIR}/checkpoints" logs

echo "=== SAC+HER ${TASK} ${STEPS} steps (CPU, fixed ent_coef=0.1) ===" | tee -a experiment.log

PYTHONPATH="${ROOT}" "${PY}" repro/train_sac_her.py \
  --task "${TASK}" \
  --steps "${STEPS}" \
  --eval-episodes "${EVAL_EPS}" \
  --checkpoint-every 5000 \
  --random-baseline \
  --n-sampled-goal 8 \
  --learning-starts 5000 \
  --ent-coef 0.1 \
  --out-dir "${OUT_DIR}" 2>&1 | tee "logs/sac_her_$(echo "${TASK}" | tr '[:upper:]' '[:lower:]').log"