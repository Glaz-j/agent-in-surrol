import math

u = 0.01 * robo.world_scale
ceiling = 0.745 * robo.world_scale

def active():
    s = robo.state()
    return not (s.success or s.terminated or s.truncated) and s.steps_left > 0

def nearest_yaw(s):
    if s.object_yaw is None:
        return None
    current = s.tip_euler[2]
    return current + (s.object_yaw - current + math.pi / 2) % math.pi - math.pi / 2

def motion(point, grip, arm, speed, limit, tolerance, yaw=None):
    if not active():
        return None
    return robo.move_to(list(point), gripper=grip, arm=arm,
                        target_yaw=yaw, step_clip=speed * u,
                        tol=tolerance * u,
                        max_steps=min(limit, robo.state().steps_left))

def jaws(closed, arm, count):
    if active():
        return robo.set_gripper(closed, arm=arm,
                                steps=min(count, robo.state().steps_left))
    return None

def report(phase):
    a = robo.state(0)
    b = robo.state(1)
    print(phase, 'step', a.step, 'remaining', a.steps_left,
          'holding', a.holding, b.holding, 'success', a.success)
