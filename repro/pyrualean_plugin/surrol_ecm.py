"""PyRUA-Lean adapter for the SurRoL **ECM** (endoscope) tasks.

Installed as ``pyrualean/surrol_ecm.py`` by
``python -m repro.pyrualean_plugin.install``.

The ECM is a separate robot class (``EcmRobot``), not a ``SurrolRobot`` mode:
it has no jaws, no ``set_gripper``, no ``holding``, and it reports a camera
frame instead of a grasp point.  One ``RobotAdapter`` can only carry one robot
class, so the two SurRoL arms are two robots.
"""

from __future__ import annotations

import sys

try:
    from ._surrol_repo import REPO_ROOT
except ImportError as exc:  # pragma: no cover - only when imported un-installed
    raise ImportError(
        "pyrualean.surrol_ecm is being imported from repro/pyrualean_plugin, not "
        "from an installed PyRUA-Lean package tree; run "
        "`envs/surrol-py311/bin/python -m repro.pyrualean_plugin.install` first"
    ) from exc

if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from repro.code_as_action.surrol_ecm_adapter import EcmRobot  # noqa: E402
from repro.code_as_action.surrol_ecm_adapter import register as _register  # noqa: E402

#: The adapter PyRUA-Lean's ``get_adapter("surrol_ecm")`` returns.
ADAPTER = _register(host="pyrualean.hosts.surrol_native")

__all__ = ["ADAPTER", "EcmRobot"]