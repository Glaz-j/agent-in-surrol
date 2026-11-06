import math

s_initial = robo.state(0)
u = 0.01 * s_initial.world_scale
ceiling = 0.745 * s_initial.world_scale

def active():
    s = robo.state(0)
    return not (s.success or s.terminated or s.truncated) and s.steps_left > 0

def aligned_yaw(s):
    if s.object_yaw is None:
        return None
    difference = (s.object_yaw - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
    return s.tip_euler[2] + difference

def travel(point, grip, arm, speed, limit, yaw=None):
    if not active() or limit < 1:
        return None
    result = robo.move_to(list(point), gripper=grip, arm=arm,
                          target_yaw=yaw, step_clip=speed,
                          max_steps=min(limit, robo.state(0).steps_left))
    print('move', arm, result.reached, result.angle_reached, result.final_dist, robo.state(0).steps_left)
    return result

def jaw(closed, arm, count):
    if active():
        result = robo.set_gripper(closed, arm=arm,
                                  steps=min(count, robo.state(0).steps_left))
        print('jaw', arm, closed, result.jaws_blocked, result.grasp_constraint)

def exact_approach(point, arm, yaw, limit):
    result = travel(point, 1.0, arm, 0.5*u, limit, yaw)
    if result is None or not active():
        return False
    if not result.reached and result.final_dist < 0.4*u and robo.state(0).steps_left > 20:
        result = travel(point, 1.0, arm, 0.3*u, 2, yaw)
    return result is not None and result.reached
