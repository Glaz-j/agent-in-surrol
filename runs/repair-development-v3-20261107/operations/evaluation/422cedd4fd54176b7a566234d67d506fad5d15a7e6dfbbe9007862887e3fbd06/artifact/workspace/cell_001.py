import math

def running():
    q = robo.state()
    return not q.terminated and not q.truncated and q.steps_left > 0

def travel(point, grip, arm, speed, limit, yaw=None, precision=None, reserve=0):
    q = robo.state(arm)
    count = min(limit, q.steps_left - reserve)
    if q.terminated or q.truncated or count <= 0:
        return None
    return robo.move_to(list(point), gripper=grip, arm=arm,
                        target_yaw=yaw, step_clip=speed, tol=precision,
                        max_steps=count)

def jaws(closed, arm, count):
    q = robo.state(arm)
    if q.terminated or q.truncated or q.steps_left <= 0:
        return None
    return robo.set_gripper(closed, arm=arm, steps=min(count, q.steps_left))

def together(p0, c0, p1, c1, a0, a1, speed, limit):
    q = robo.state()
    if q.terminated or q.truncated or q.steps_left <= 0:
        return None
    return robo.move_to_both(list(p0), c0, list(p1), c1,
                             target_angle0=a0, target_angle1=a1,
                             step_clip=speed, max_steps=min(limit, q.steps_left))

def log_phase(label):
    a = robo.state(0)
    b = robo.state(1)
    print(label, 'step', a.step, 'left', a.steps_left,
          'holding', a.holding, b.holding, 'distance', a.goal_dist,
          'success', a.success)
