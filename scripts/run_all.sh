#!/usr/bin/env bash
# 一键运行 SurRoL 全部 10 个任务的无头验证（CPU-only）。
# 用法： bash scripts/run_all.sh [steps]
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="${ROOT}/envs/surrol-py311/bin/python"
STEPS="${1:-60}"

if [[ ! -x "${PY}" ]]; then
  echo "找不到 Python 环境：${PY}" >&2
  echo "请先按 README.md 的『环境搭建』一节创建环境。" >&2
  exit 1
fi

cd "${ROOT}"
mkdir -p results/frames logs

echo "=== SurRoL headless: all 10 tasks (oracle, ${STEPS} steps) ===" | tee -a experiment.log
"${PY}" repro/run_headless_demo.py \
  --all --oracle --steps "${STEPS}" \
  --json-out results/all_tasks.json 2>&1 | tee -a experiment.log