"""Remove only the remembered-target suppression from the fixed comparator."""
from repro.recovery_motion_progress.control import ProgressMotion


class YieldOnlyMotion(ProgressMotion):
    def move_to(self, xyz, gripper, *, arm=0, target_yaw=None, target_pitch=None,
                tol=None, step_clip=None, max_steps=40):
        self.stopped = None
        return super().move_to(xyz, gripper, arm=arm, target_yaw=target_yaw,
            target_pitch=target_pitch, tol=tol, step_clip=step_clip, max_steps=max_steps)
