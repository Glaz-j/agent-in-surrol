import math

S = robo.state(0).world_scale
u = 0.01 * S
ceiling = 0.745 * S
fine = 0.02 * u

def active():
    s = robo.state(0)
    return not (s.success or s.terminated or s.truncated) and s.steps_left > 0

def distance(a, b):
    return math.sqrt(sum([(a[k] - b[k]) ** 2 for k in range(3)]))

def aligned_angle(s):
    if s.object_yaw is None:
        return None
    delta = (s.object_yaw - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
    return s.tip_euler[2] + delta

def motion(p, grip, arm, speed, limit, tolerance=None, angle=None):
    if not active():
        return None
    if tolerance is None:
        tolerance = fine
    return robo.move_to(list(p), grip, arm=arm, target_yaw=angle,
                        tol=tolerance, step_clip=speed * u,
                        max_steps=min(limit, robo.state(0).steps_left))

def paired(p0, grip0, p1, grip1, speed, limit, angle0=None, angle1=None):
    if not active():
        return None
    return robo.move_to_both(list(p0), grip0, list(p1), grip1,
                             target_angle0=angle0, target_angle1=angle1,
                             tol=0.04 * u, step_clip=speed * u,
                             max_steps=min(limit, robo.state(0).steps_left))

def jaws(closed, arm, count):
    if not active():
        return None
    return robo.set_gripper(closed, arm=arm,
                            steps=min(count, robo.state(0).steps_left))

def report(phase):
    a = robo.state(0)
    b = robo.state(1)
    print(phase, 'step', a.step, 'left', a.steps_left,
          'holding', a.holding, b.holding, 'distance', a.goal_dist,
          'success', a.success)
