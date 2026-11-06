import math

def active():
    s = robo.state(0)
    return not (s.success or s.terminated or s.truncated) and s.steps_left > 0

def aligned_yaw(s):
    if s.object_yaw is None:
        return None
    current = s.tip_euler[2]
    delta = (s.object_yaw - current + math.pi / 2.0) % math.pi - math.pi / 2.0
    return current + delta

def motion(point, grip, arm, speed, limit, angle=None):
    if not active():
        return None
    remaining = robo.state(0).steps_left
    if limit < 1:
        return None
    result = robo.move_to(list(point), gripper=grip, arm=arm,
                          target_yaw=angle, step_clip=speed,
                          max_steps=min(limit, remaining))
    print('move', arm, result.reached, result.angle_reached,
          result.final_dist, robo.state(0).steps_left)
    return result

def arrived(result):
    return result is not None and result.reached

def jaws(closed, arm, count):
    if not active():
        return None
    result = robo.set_gripper(closed, arm=arm,
                              steps=min(count, robo.state(0).steps_left))
    print('jaws', arm, closed, result.jaw_opening_final,
          result.grasp_constraint)
    return result
