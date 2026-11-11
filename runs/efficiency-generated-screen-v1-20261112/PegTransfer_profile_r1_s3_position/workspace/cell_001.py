import math

u = 0.01 * robo.state().world_scale

def active():
    s = robo.state()
    return not (s.success or s.terminated or s.truncated) and s.steps_left > 0

def travel(point, grip, speed, tolerance, allowance, angle=None, reserve=0):
    if not active():
        return None
    count = min(allowance, robo.state().steps_left - reserve)
    if count <= 0:
        return None
    result = robo.move_to(list(point), gripper=grip, target_yaw=angle,
                          step_clip=speed, tol=tolerance, max_steps=count)
    print('move', robo.state().step, result.reached, result.final_dist)
    return result

def jaws(closed, count):
    if active():
        result = robo.set_gripper(closed, steps=min(count, robo.state().steps_left))
        print('jaws', robo.state().step, closed, result.grasp_constraint)

def acquire():
    s = robo.state()
    g = list(s.grasp_point)
    high = g[2] + 3.5 * u
    angle = None
    if s.object_yaw is not None:
        angle = s.tip_euler[2] + ((s.object_yaw - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2)
    hover = [g[0], g[1], g[2] + 1.5 * u]
    result = travel(hover, 1.0, u, 0.05 * u, 18, angle, reserve=12)
    if not active():
        return high
    if result is None:
        return None
    if not result.reached:
        result = travel(hover, 1.0, u, 0.05 * u, 5, angle, reserve=12)
        if not active():
            return high
        if result is None or not result.reached:
            return None
    # Keep the exact public grasp height and a slow vertical final approach.
    s = robo.state()
    g = list(s.grasp_point)
    high = g[2] + 3.5 * u
    result = travel(g, 1.0, 0.3 * u, 0.02 * u, 10, reserve=8)
    if not active():
        return high
    if result is None or not result.reached:
        return None
    jaws(True, 4)
    if not active():
        return high
    result = travel([g[0], g[1], high], -1.0, 0.4 * u, 0.02 * u, 12, reserve=1)
    if not active():
        return high
    if result is not None and result.reached and robo.state().holding:
        return high
    # Do not mistake an incomplete lift for a failed grasp.
    if result is not None and not result.reached and robo.state().holding:
        result = travel([g[0], g[1], high], -1.0, 0.4 * u, 0.02 * u, 4, reserve=1)
        if result is not None and result.reached:
            return high
    return None