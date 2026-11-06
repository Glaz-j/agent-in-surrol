import math


def active():
    s = robo.state(0)
    return not (s.success or s.terminated or s.truncated) and s.steps_left > 0


def travel(point, grip, arm, limit, pitch=None):
    if not active():
        return None
    s = robo.state(arm)
    result = robo.move_to(list(point), gripper=grip, arm=arm,
                          target_pitch=pitch, step_clip=0.5 * 0.01 * s.world_scale,
                          max_steps=min(limit, s.steps_left))
    print('travel', arm, result.reached, result.angle_reached, robo.state(arm).steps_left)
    return result


def jaw(closed, arm, count):
    if not active():
        return None
    result = robo.set_gripper(closed, arm=arm,
                              steps=min(count, robo.state(arm).steps_left))
    print('jaw', arm, closed, result.jaws_blocked, result.grasp_constraint)
    return result