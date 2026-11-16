"""Same fault worker and program, with an additional host-only observer."""
from unittest.mock import patch
from repro.recovery_gripper_fault import episode
from .observer import WorkspaceRecorder

if __name__ == '__main__':
    with patch.object(episode, 'GripperFaultRecorder', WorkspaceRecorder):
        raise SystemExit(episode.main())
