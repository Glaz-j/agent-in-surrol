import math

scale = robo.state().world_scale
unit = 0.01 * scale
ceiling = 0.745 * scale

def running():
    q = robo.state()
    return not (q.success or q.terminated or q.truncated) and q.steps_left > 0

def drive(point, grip, arm, speed, limit, yaw=None, tolerance=None):
    if not running():
        return None
    if tolerance is None:
        tolerance = 0.02 * unit
    return robo.move_to(list(point), gripper=grip, arm=arm,
                        target_yaw=yaw, tol=tolerance,
                        step_clip=speed * unit,
                        max_steps=min(limit, robo.state().steps_left))

def dual(point0, grip0, point1, grip1, speed, limit, yaw0=None, yaw1=None):
    if not running():
        return None
    return robo.move_to_both(list(point0), grip0, list(point1), grip1,
                             target_angle0=yaw0, target_angle1=yaw1,
                             tol=0.02 * unit, step_clip=speed * unit,
                             max_steps=min(limit, robo.state().steps_left))

def jaws(closed, arm, count):
    if not running():
        return None
    return robo.set_gripper(closed, arm=arm,
                            steps=min(count, robo.state().steps_left))

def report(phase):
    a = robo.state(0)
    b = robo.state(1)
    print(phase, a.step, a.steps_left, a.holding, b.holding, a.goal_dist, a.success)

def deliver():
    if not running() or not robo.state(0).holding:
        return
    q = robo.state(0)
    destination = q.place_point
    if destination is None:
        destination = q.desired_goal
    target = [destination[0], destination[1], q.tip_pos[2]]
    result = drive(target, -1.0, 0, 0.7, 12)
    if not running():
        return
    if result is not None and not result.reached and robo.state(0).holding:
        drive(target, -1.0, 0, 0.4, 3)
    if not running():
        return
    q = robo.state(0)
    if q.holding:
        lateral_error = math.hypot(q.tip_pos[0] - target[0], q.tip_pos[1] - target[1])
        if lateral_error <= 0.12 * unit:
            jaws(False, 0, 6)
    report('delivery')

def recover_left():
    if not running():
        return
    q = robo.state(0)
    if q.holding:
        deliver()
        return
    if robo.state(1).holding or q.steps_left < 12 or q.grasp_point is None:
        return
    g = list(q.grasp_point)
    if g[1] < 0.0 or g[1] > 0.05 * scale:
        return
    top = min(ceiling, g[2] + 3.0 * unit)
    hover = [g[0], g[1], min(ceiling, g[2] + unit)]
    drive(hover, 1.0, 0, 1.0, 5, q.object_yaw + math.pi)
    result = drive(g, 1.0, 0, 0.4, 4)
    if not running():
        return
    if result is None or (not result.reached and result.final_dist > 0.3 * unit):
        return
    jaws(True, 0, 3)
    drive([g[0], g[1], top], -1.0, 0, 0.7, 6)
    if running() and robo.state(0).holding:
        deliver()
