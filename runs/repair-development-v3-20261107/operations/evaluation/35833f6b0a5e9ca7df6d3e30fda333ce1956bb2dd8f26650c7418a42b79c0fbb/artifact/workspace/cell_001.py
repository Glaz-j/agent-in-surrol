import math


def active():
    s = robo.state()
    return not (s.success or s.terminated or s.truncated) and s.steps_left > 0


def nearest_yaw(s):
    if s.object_yaw is None:
        return None
    delta = (s.object_yaw - s.tip_euler[2] + math.pi / 2.0) % math.pi - math.pi / 2.0
    return s.tip_euler[2] + delta


def travel(label, point, jaw, speed, limit, reserve=0, angle=None, tolerance=None):
    if not active():
        return None
    allowance = min(limit, robo.state().steps_left - reserve)
    if allowance <= 0:
        return None
    result = robo.move_to(list(point), gripper=jaw, target_yaw=angle,
                          step_clip=speed, tol=tolerance, max_steps=allowance)
    print(label, 'reached', result.reached, 'steps', result.steps_used,
          'distance', result.final_dist, 'remaining', robo.state().steps_left)
    return result


def jaws(closed, count):
    if active():
        result = robo.set_gripper(closed, steps=min(count, robo.state().steps_left))
        print('jaws', closed, 'blocked', result.jaws_blocked,
              'holding', robo.state().holding, 'remaining', robo.state().steps_left)
