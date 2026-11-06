import math

def active():
    q = robo.state()
    return not q.terminated and not q.truncated and q.steps_left > 0

def travel(point, grip, arm, speed, limit, angle=None):
    if not active():
        return None
    return robo.move_to(list(point), grip, arm=arm, target_yaw=angle,
                        step_clip=speed, max_steps=min(limit, robo.state().steps_left))

def jaw(closed, arm, count):
    if not active():
        return None
    return robo.set_gripper(closed, arm=arm,
                            steps=min(count, robo.state().steps_left))

def separation(a, b):
    return math.sqrt(sum([(a[k]-b[k])**2 for k in range(3)]))

def pickup(u, ceiling):
    q = robo.state(1)
    g = list(q.grasp_point)
    down = travel(g, 1.0, 1, 0.5*u, 6, q.object_yaw)
    if down is None or not active():
        return None
    # The source block can move during approach. Use its current grasp link,
    # never descend below it, and correct residual error before closing.
    q = robo.state(1)
    fresh = list(q.grasp_point)
    if not down.reached or separation(q.tip_pos, fresh) > 0.012*u:
        down = travel(fresh, 1.0, 1, 0.3*u, 3, q.object_yaw)
        if down is None or not down.reached or not active():
            return None
    q = robo.state(1)
    g = list(q.grasp_point)
    if separation(q.tip_pos, g) > 0.025*u:
        return None
    high = min(g[2] + 3.0*u, ceiling - 0.05*u)
    jaw(True, 1, 3)
    lifted = travel([g[0], g[1], high], -1.0, 1, 0.7*u, 6)
    if lifted is None:
        return None
    print('pickup', lifted.reached, robo.state(1).holding, robo.state(1).steps_left)
    return high
