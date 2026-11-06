"""阶段 1：LLM code-as-action 驱动 SurRoL 的可行性验证。

把 PyRUA-Lean 的 ``robo`` 接口嫁接到 SurRoL 上，验证"让 LLM 写一段
``run(robo)`` 程序、由模拟器执行"这种范式在手术机器人任务上是否成立。

本阶段只做**运动层 + 状态观测**，不做视觉：LLM 直接读精确坐标。
"""

from __future__ import annotations

import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_ROOT = _HERE.parents[1]

for _p in (
    str(_ROOT),
    str(_ROOT / "resources" / "external" / "PyRUA-Lean-main" / "src"),
    str(_ROOT / "resources" / "official_code" / "SurRoL"),
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

del _HERE, _ROOT, _p