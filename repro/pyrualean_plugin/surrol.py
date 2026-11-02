"""PyRUA-Lean adapter for the SurRoL **PSM** tasks.

Installed as ``pyrualean/surrol.py`` by ``python -m repro.pyrualean_plugin.install``.
The robot class itself lives in this repository
(``repro/code_as_action/surrol_adapter.py``); this file only teaches PyRUA-Lean
that it exists, what to call it and where its host module is.

``pyrualean.play --robot surrol`` then boots ``pyrualean.hosts.surrol_native``
and runs a policy against ``SurrolRobot``.
"""

from __future__ import annotations

import sys

try:
    from ._surrol_repo import REPO_ROOT
except ImportError as exc:  # pragma: no cover - only when imported un-installed
    raise ImportError(
        "pyrualean.surrol is being imported from repro/pyrualean_plugin, not from "
        "an installed PyRUA-Lean package tree; run "
        "`envs/surrol-py311/bin/python -m repro.pyrualean_plugin.install` first"
    ) from exc

if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from repro.code_as_action.surrol_adapter import SurrolRobot  # noqa: E402
from repro.code_as_action.surrol_adapter import register as _register  # noqa: E402

#: The adapter PyRUA-Lean's ``get_adapter("surrol")`` returns.
ADAPTER = _register(host="pyrualean.hosts.surrol_native")

__all__ = ["ADAPTER", "SurrolRobot"]