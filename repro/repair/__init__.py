"""Development-only program repair with frozen evidence and native execution.

Original P0 policies remain the untouched whole-response sequences in
repro.offline; all new search artifacts belong to a separate repair campaign.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
for path in (ROOT, ROOT / "resources/external/PyRUA-Lean-main/src", ROOT / "resources/official_code/SurRoL"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
del path
