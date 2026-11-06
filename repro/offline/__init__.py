"""Fixed generated-code baselines, replayed without additional model calls."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
for path in (ROOT, ROOT / "resources/external/PyRUA-Lean-main/src", ROOT / "resources/official_code/SurRoL"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
del path
