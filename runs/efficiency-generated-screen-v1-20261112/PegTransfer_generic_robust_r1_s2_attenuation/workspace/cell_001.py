import math


def active():
    s = robo.state()
    return not (s.success or s.terminated or s.truncated) and s.steps_left > 0


def distance(a, b):
    return math.sqrt(sum([(a[i] - b[i]) ** 2 for i in range(3)]))


def nearest_yaw(s):
    if s.object_yaw is None:
        return None
    current = s.tip_euler[2]
    delta = (s.object_yaw - current + math.pi / 2) % math.pi - math.pi / 2
    return current + delta


def travel(label, target, grip, speed, tolerance, angle=None, reserve=0):
    result = None
    for correction in range(2):
        if not active():
            return result
        before = robo.state()
        available = before.steps_left - reserve
        if available <= 0:
            return result
        gap = distance(before.tip_pos, target)
        allowance = min(available, max(3, int(math.ceil(gap / speed)) + 5))
        result = robo.move_to(target, gripper=grip, target_yaw=angle,
                              step_clip=speed, tol=tolerance, max_steps=allowance)
        print(label, 'steps', result.steps_used, 'reached', result.reached,
              'remaining', robo.state().steps_left)
        if result.reached or not active():
            return result
        after = robo.state()
        if distance(before.tip_pos, after.tip_pos) < 0.02 * 0.01 * after.world_scale:
            return result
    return result


def jaw(close, count):
    if active():
        result = robo.set_gripper(close, steps=min(count, robo.state().steps_left))
        print('close' if close else 'release', 'steps', result.steps_used,
              'holding', robo.state().holding)
        return result
    return None