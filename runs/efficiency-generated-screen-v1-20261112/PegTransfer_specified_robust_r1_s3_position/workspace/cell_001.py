import math

s0 = robo.state()
u = 0.01 * s0.world_scale

def active():
    s = robo.state()
    return not (s.success or s.terminated or s.truncated) and s.steps_left > 0

def travel(target, jaw, speed, tolerance, reserve=0, yaw=None):
    # Short servo batches allow progress checks, not open-loop waypoints.
    target = list(target)
    for batch in range(10):
        if not active():
            return False
        before = robo.state()
        available = before.steps_left - reserve
        if available <= 0:
            return False
        distance_before = math.dist(before.tip_pos, target)
        result = robo.move_to(target, gripper=jaw, target_yaw=yaw,
                              step_clip=speed, tol=tolerance,
                              max_steps=min(6, available))
        after = robo.state()
        if after.success:
            return True
        if result.reached:
            return True
        if after.truncated or result.steps_used == 0:
            return False
        distance_after = math.dist(after.tip_pos, target)
        if distance_before - distance_after < 0.002 * u:
            return False
    return False

def jaws(closed, count):
    if active():
        robo.set_gripper(closed, steps=min(count, robo.state().steps_left))

def aligned_yaw(s):
    if s.object_yaw is None:
        return None
    return s.object_yaw + math.pi * round((s.tip_euler[2] - s.object_yaw) / math.pi)
