import math


def running():
    s = robo.state(0)
    return not (s.success or s.terminated or s.truncated) and s.steps_left > 0


def travel(point, grip, arm, limit, pitch=None):
    if not running():
        return None
    s = robo.state(arm)
    result = robo.move_to(list(point), gripper=grip, arm=arm,
                          target_pitch=pitch,
                          step_clip=0.5 * 0.01 * s.world_scale,
                          max_steps=min(limit, s.steps_left))
    print('travel', arm, result.reached, result.angle_reached,
          result.steps_used, robo.state(arm).steps_left)
    return result


def jaws(closed, arm, count):
    if not running():
        return None
    result = robo.set_gripper(closed, arm=arm,
                              steps=min(count, robo.state(arm).steps_left))
    print('jaws', arm, closed, result.jaws_blocked, result.grasp_constraint)
    return result
