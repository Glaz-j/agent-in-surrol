"""Use the qualified worker wiring with the explicit fixed progress comparator."""
from unittest.mock import patch
from repro.recovery_interruptible_motion_v2 import episode as qualified
from .control import ProgressMotion


if __name__ == '__main__':
    with patch.object(qualified, 'SegmentedMotion', ProgressMotion):
        raise SystemExit(qualified.main())
