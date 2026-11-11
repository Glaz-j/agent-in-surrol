import math


def active():
    q = robo.state()
    return not (q.success or q.terminated or q.truncated) and q.steps_left > 0


def travel(point, grip, speed, tolerance, limit, angle=None):
    if not active():
        return None
    count = min(int(limit), robo.state().steps_left)
    if count < 1:
        return None
    return robo.move_to(list(point), gripper=grip, target_yaw=angle,
                        step_clip=speed, tol=tolerance, max_steps=count)


def jaws(closed, count):
    if active():
        return robo.set_gripper(closed, steps=min(count, robo.state().steps_left))
    return None
