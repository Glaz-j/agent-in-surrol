"""Content identities for the new executor and all reused frozen dependencies."""
import hashlib
from pathlib import Path

from . import ROOT
from repro.offline.identity import digest, implementation_identity as offline_identity


def implementation_identity():
    """Git commits/results may change; executable sources and environment may not."""
    # Load the runtime-dependent checker only when measuring executable identity.
    from .candidate import STATIC_CHECK_VERSION

    files = sorted(path for path in Path(__file__).parent.rglob("*")
                   if path.is_file() and path.suffix in (".py", ".md")
                   and "__pycache__" not in path.parts)
    entries = {path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
               for path in files}
    return {"schema": "pyrua-surrol-repair-implementation-v1",
            "static_checker_version": STATIC_CHECK_VERSION,
            "repair_sources": {"sha256": digest(entries), "files": entries},
            "frozen_dependencies": offline_identity()}


def verify_implementation(expected=None):
    """A future immutable suite can supply its frozen identity before dispatch."""
    actual = implementation_identity()
    if expected is not None and expected != actual:
        raise ValueError("repair implementation, evaluator or environment drifted")
    return actual
