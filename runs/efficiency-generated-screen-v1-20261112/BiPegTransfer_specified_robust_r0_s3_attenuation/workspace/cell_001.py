import math

u = 0.01 * robo.world_scale
ceiling = 0.745 * robo.world_scale

def active():
    q = robo.state()
    return not q.terminated and not q.truncated and q.steps_left > 0

def distance(a, b):
    return math.sqrt(sum([(a[i] - b[i]) ** 2 for i in range(3)]))

def go(p, grip, arm, speed, tolerance, angle=None):
    for attempt in range(3):
        if not active():
            return False
        before = distance(robo.state(arm).tip_pos, p)
        result = robo.move_to(list(p), grip, arm=arm, target_yaw=angle,
                              step_clip=speed, tol=tolerance,
                              max_steps=min(8, robo.state().steps_left))
        if result.reached:
            return True
        if not active():
            return False
        if before - result.final_dist < 0.01 * u:
            break
    return distance(robo.state(arm).tip_pos, p) <= tolerance

def jaws(closed, arm, count):
    if active():
        return robo.set_gripper(closed, arm=arm,
                                steps=min(count, robo.state().steps_left))
    return None

def paired(p0, grip0, p1, grip1, speed, angle0=None, angle1=None):
    if not active():
        return
    result = robo.move_to_both(list(p0), grip0, list(p1), grip1,
                              target_angle0=angle0, target_angle1=angle1,
                              step_clip=speed, tol=0.03*u,
                              max_steps=min(10, robo.state().steps_left))
    if active() and not result.first.reached:
        go(p0, grip0, 0, speed, 0.03*u, angle0)
    if active() and not result.second.reached:
        go(p1, grip1, 1, speed, 0.03*u, angle1)
