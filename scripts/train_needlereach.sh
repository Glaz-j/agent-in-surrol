#!/usr/bin/env bash
# 兼容旧命令的薄封装：等价于 `bash scripts/train_rl.sh NeedleReach [steps] [eval_episodes]`。
# 用法： bash scripts/train_needlereach.sh [steps] [eval_episodes]
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
exec bash "${ROOT}/scripts/train_rl.sh" NeedleReach "${1:-30000}" "${2:-30}"