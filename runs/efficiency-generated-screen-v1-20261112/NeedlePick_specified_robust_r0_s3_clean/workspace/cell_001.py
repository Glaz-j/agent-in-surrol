import math

u = 0.01 * robo.state().world_scale

def active():
    s = robo.state()
    return not (s.success or s.terminated or s.truncated) and s.steps_left > 0

def distance(a, b):
    return math.sqrt(sum([(a[i] - b[i]) ** 2 for i in range(3)]))

def drive(point, grip, speed, tolerance, allowance, yaw=None):
    if not active():
        return None
    s = robo.state()
    return robo.move_to(list(point), gripper=grip, target_yaw=yaw,
                        tol=tolerance, step_clip=speed,
                        max_steps=min(allowance, s.steps_left))

def jaw(close, count):
    if active():
        return robo.set_gripper(close, steps=min(count, robo.state().steps_left))
    return None

def nearest_grasp_yaw(s):
    if s.object_yaw is None:
        return None
    current = s.tip_euler[2]
    return current + (s.object_yaw - current + math.pi / 2.0) % math.pi - math.pi / 2.0
