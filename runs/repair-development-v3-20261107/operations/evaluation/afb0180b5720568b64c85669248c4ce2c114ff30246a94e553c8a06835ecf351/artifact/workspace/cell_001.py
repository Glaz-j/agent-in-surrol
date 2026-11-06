import math


def running():
    s = robo.state()
    return not (s.success or s.terminated or s.truncated) and s.steps_left > 0


def travel(point, jaw, speed, limit, reserve=0, angle=None, tolerance=None):
    s = robo.state()
    available = s.steps_left - reserve
    if not running() or available <= 0:
        return None
    result = robo.move_to(
        list(point), gripper=jaw, target_yaw=angle,
        step_clip=speed, tol=tolerance,
        max_steps=min(limit, available))
    print('move', result.reached, result.final_dist, 'steps', result.steps_used)
    return result


def jaws(closed, count, reserve=0):
    s = robo.state()
    available = s.steps_left - reserve
    if not running() or available <= 0:
        return None
    result = robo.set_gripper(closed, steps=min(count, available))
    print('jaws', closed, result.jaws_blocked, result.grasp_constraint)
    return result


def horizontal_distance(a, b):
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2)
