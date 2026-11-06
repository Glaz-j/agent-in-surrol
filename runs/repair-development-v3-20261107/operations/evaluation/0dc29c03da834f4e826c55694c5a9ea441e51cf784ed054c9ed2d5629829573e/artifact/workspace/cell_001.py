import math


def active():
    s = robo.state(0)
    return not (s.terminated or s.truncated) and s.steps_left > 0


def aligned_yaw(s):
    if s.object_yaw is None:
        return None
    delta = (s.object_yaw - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
    return s.tip_euler[2] + delta


def travel(point, grip, arm, speed, limit, yaw=None, reserve=0):
    if not active():
        return None
    count = min(limit, robo.state(0).steps_left - reserve)
    if count <= 0:
        return None
    result = robo.move_to(list(point), grip, arm=arm, target_yaw=yaw,
                          step_clip=speed, max_steps=count)
    print('move', arm, result.reached, result.steps_used, robo.state(0).steps_left)
    return result


def jaws(closed, arm, count):
    if not active():
        return None
    result = robo.set_gripper(closed, arm=arm,
                              steps=min(count, robo.state(0).steps_left))
    print('jaw', arm, closed, result.grasp_constraint)
    return result


def arrived(result):
    return result is not None and result.reached
