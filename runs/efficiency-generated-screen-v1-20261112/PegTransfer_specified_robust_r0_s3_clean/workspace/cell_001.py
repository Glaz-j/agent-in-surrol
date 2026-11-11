import math

u = 0.01 * robo.state().world_scale

def running():
    s = robo.state()
    return not (s.success or s.terminated or s.truncated) and s.steps_left > 0

def drive(target, grip, speed, tolerance, yaw=None, reserve=1):
    # Short observation intervals do not change the servo's arrival tolerance.
    # Continue progressing moves rather than imposing a fixed waypoint budget.
    for iteration in range(50):
        before = robo.state()
        if before.success:
            return True
        available = before.steps_left - reserve
        if before.terminated or before.truncated or available <= 0:
            return False
        result = robo.move_to(
            list(target), gripper=grip, target_yaw=yaw,
            step_clip=speed, tol=tolerance,
            max_steps=min(6, available))
        after = robo.state()
        if after.success or result.reached:
            return True
        if after.truncated or result.steps_used == 0:
            return False
        old_error = math.dist(before.tip_pos, target)
        new_error = math.dist(after.tip_pos, target)
        if old_error - new_error < 0.005 * u:
            # Do not spend the episode pushing against a workspace limit.
            return False
    return False

def jaw(closed, count):
    s = robo.state()
    if running():
        robo.set_gripper(closed, steps=min(count, s.steps_left))

def grasp_yaw(s):
    if s.object_yaw is None:
        return None
    # The two parallel-jaw orientations are equivalent; turn the shorter way.
    delta = (s.object_yaw - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
    return s.tip_euler[2] + delta
