#!/usr/bin/env bash
# 按固定 commit 拉取两个上游仓库，目录名与开发时保持一致
# （repro/code_as_action/__init__.py 按这两个路径装 sys.path）。
#
#   resources/official_code/SurRoL              med-air/SurRoL
#   resources/external/PyRUA-Lean-main          DAGroup-PKU/PyRUA-Lean
#
# 可重复执行：已存在则只做 commit 校验。
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

SURROL_URL="https://github.com/med-air/SurRoL.git"
SURROL_SHA="a903fa6de40b41e1cad12ddd2d4a6758ec78e817"
SURROL_DIR="$ROOT/resources/official_code/SurRoL"

PYRUA_URL="https://github.com/DAGroup-PKU/PyRUA-Lean.git"
PYRUA_SHA="20dbb21e823030077ff4ddd4463cb91e36277515"
PYRUA_DIR="$ROOT/resources/external/PyRUA-Lean-main"

fetch_pinned() {
    local url="$1" dest="$2" sha="$3"

    if [ -d "$dest/.git" ]; then
        echo "== 已存在：$dest"
    else
        echo "== 克隆：$url"
        mkdir -p "$(dirname "$dest")"
        git clone --quiet "$url" "$dest"
    fi

    # SurRoL 的默认分支是 SR-VPPV，目标 commit 在 main 上，因此显式取。
    git -C "$dest" fetch --quiet origin "$sha" 2>/dev/null || true
    git -C "$dest" checkout --quiet "$sha"

    local head
    head="$(git -C "$dest" rev-parse HEAD)"
    if [ "$head" != "$sha" ]; then
        echo "!! $dest 停在 $head，期望 $sha" >&2
        return 1
    fi
    echo "   OK  $head"
}

fetch_pinned "$SURROL_URL" "$SURROL_DIR" "$SURROL_SHA"
fetch_pinned "$PYRUA_URL"  "$PYRUA_DIR"  "$PYRUA_SHA"

cat <<'EOF'

上游已就位。下一步：

  python3.11 -m venv envs/surrol-py311
  envs/surrol-py311/bin/pip install -r requirements.txt

验证：

  envs/surrol-py311/bin/python -m repro.code_as_action.oracle_ceiling --seeds 0-9
  envs/surrol-py311/bin/python -m repro.code_as_action.selftest_policy --seeds 0-9
EOF