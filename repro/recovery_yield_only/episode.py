"""Run the ablation through the previously qualified native worker factory."""
from unittest.mock import patch
from repro.recovery_interruptible_motion_v2 import episode as qualified
from .control import YieldOnlyMotion


if __name__ == '__main__':
    with patch.object(qualified, 'SegmentedMotion', YieldOnlyMotion):
        raise SystemExit(qualified.main())
