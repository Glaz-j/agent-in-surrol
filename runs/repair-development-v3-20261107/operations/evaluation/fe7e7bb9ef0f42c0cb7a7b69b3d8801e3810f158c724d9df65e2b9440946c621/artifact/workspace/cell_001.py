import math

s_initial = robo.state(0)
unit = 0.01 * s_initial.world_scale
ceiling = 0.745 * s_initial.world_scale

def active():
    s = robo.state(0)
    return not (s.success or s.terminated or s.truncated) and s.steps_left > 0

def move_tip(point, grip, arm, speed, limit, yaw=None):
    s = robo.state(arm)
    if not active() or limit < 1:
        return None
    result = robo.move_to(list(point), gripper=grip, arm=arm,
                          target_yaw=yaw, step_clip=speed,
                          max_steps=min(limit, s.steps_left))
    print('move', arm, result.reached, result.angle_reached, robo.state(arm).step)
    return result

def jaws(closed, arm, count):
    if not active():
        return None
    result = robo.set_gripper(closed, arm=arm,
                              steps=min(count, robo.state(arm).steps_left))
    print('jaw', arm, closed, result.jaw_opening_final, result.grasp_constraint)
    return result
