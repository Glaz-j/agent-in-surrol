"""Matched cells/direct-primitive SurRoL experiments on pinned PyRUA-Lean."""
from pathlib import Path
import sys

_ROOT = Path(__file__).resolve().parents[2]
for _path in (_ROOT, _ROOT / "resources/external/PyRUA-Lean-main/src",
              _ROOT / "resources/official_code/SurRoL"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))
del _path

CORRECTION_VERSION = "surrol-text-v2"
INFORMATION_CONDITION = "legacy-exact-state-with-task-expert-knowledge"
