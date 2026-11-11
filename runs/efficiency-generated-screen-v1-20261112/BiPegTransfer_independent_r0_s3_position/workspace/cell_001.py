import math

u = 0.01 * robo.world_scale
ceiling = 0.745 * robo.world_scale

def active():
    q = robo.state()
    return not (q.success or q.terminated or q.truncated) and q.steps_left > 0

def aligned_yaw(q):
    if q.object_yaw is None:
        return None
    a = q.tip_euler[2]
    return a + (q.object_yaw - a + math.pi / 2) % math.pi - math.pi / 2

def travel(p, grip, arm, speed, tolerance, limit, yaw=None, reserve=0):
    q = robo.state(arm)
    count = min(limit, q.steps_left - reserve)
    if not active() or count <= 0:
        return None
    return robo.move_to(list(p), gripper=grip, arm=arm,
                        target_yaw=yaw, step_clip=speed*u,
                        tol=tolerance*u, max_steps=count)

def jaws(closed, arm, count):
    if not active():
        return None
    return robo.set_gripper(closed, arm=arm,
                            steps=min(count, robo.state().steps_left))

def arrived(result):
    return result is not None and result.reached

def report(phase):
    q0 = robo.state(0)
    q1 = robo.state(1)
    print(phase, 'step', q0.step, 'remaining', q0.steps_left,
          'holding', q0.holding, q1.holding, 'success', q0.success)
