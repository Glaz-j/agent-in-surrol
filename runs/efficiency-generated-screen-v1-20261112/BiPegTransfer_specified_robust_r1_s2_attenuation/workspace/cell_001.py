import math

S = robo.world_scale
u = 0.01 * S
ceiling = 0.745 * S

def active():
    s = robo.state()
    return not s.terminated and not s.truncated and s.steps_left > 0

def distance(a, b):
    return math.sqrt(sum([(a[i] - b[i]) ** 2 for i in range(3)]))

def jaw(arm, closed, count):
    if active():
        return robo.set_gripper(closed, arm=arm, steps=min(count, robo.state().steps_left))
    return None

def travel(arm, target, grip, speed, allowance=10, yaw=None, tolerance=None):
    if tolerance is None:
        tolerance = 0.02 * u
    result = None
    for attempt in range(3):
        if not active():
            break
        before = robo.state(arm)
        result = robo.move_to(list(target), grip, arm=arm, target_yaw=yaw,
                              step_clip=speed, tol=tolerance,
                              max_steps=min(allowance if attempt == 0 else 4, before.steps_left))
        if result.reached or not active():
            break
        after = robo.state(arm)
        progress = distance(before.tip_pos, target) - distance(after.tip_pos, target)
        if progress < 0.01 * u:
            break
    return result

def paired(p0, grip0, p1, grip1, speed, yaw0=None, yaw1=None):
    result = None
    for attempt in range(3):
        if not active():
            break
        a = robo.state(0)
        b = robo.state(1)
        result = robo.move_to_both(list(p0), grip0, list(p1), grip1,
                                  target_angle0=yaw0, target_angle1=yaw1,
                                  step_clip=speed, tol=0.03*u,
                                  max_steps=min(12 if attempt == 0 else 4, a.steps_left))
        if (result.first.reached and result.second.reached) or not active():
            break
        progress = distance(a.tip_pos, p0) + distance(b.tip_pos, p1)
        progress -= distance(robo.state(0).tip_pos, p0) + distance(robo.state(1).tip_pos, p1)
        if progress < 0.01*u:
            break
    return result

def grasp_arrived(arm, target, result):
    if result is not None and result.reached:
        return True
    s = robo.state(arm)
    lateral = math.hypot(s.tip_pos[0]-target[0], s.tip_pos[1]-target[1])
    dz = s.tip_pos[2]-target[2]
    # Contact can stop the open jaws just above the exact grasp link.
    return lateral <= 0.04*u and -0.02*u <= dz <= 0.28*u
