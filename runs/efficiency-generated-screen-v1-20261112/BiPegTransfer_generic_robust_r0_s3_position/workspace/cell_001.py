import math

u = 0.01 * robo.state().world_scale
ceiling = 0.745 * robo.state().world_scale

def active():
    s = robo.state()
    return not (s.success or s.terminated or s.truncated) and s.steps_left > 0

def aligned(s):
    if s.object_yaw is None:
        return None
    a = s.tip_euler[2]
    return a + (s.object_yaw - a + math.pi / 2) % math.pi - math.pi / 2

def go(p, grip, arm, speed, count, tolerance=0.02, yaw=None):
    if not active():
        return None
    r = robo.move_to(list(p), gripper=grip, arm=arm,
                     target_yaw=yaw, step_clip=speed*u,
                     tol=tolerance*u,
                     max_steps=min(count, robo.state().steps_left))
    print('move', arm, r.steps_used, r.reached, r.final_dist)
    return r

def together(p0, grip0, p1, grip1, speed, count, yaw0=None, yaw1=None, tolerance=0.02):
    if not active():
        return None
    r = robo.move_to_both(list(p0), grip0, list(p1), grip1,
                          target_angle0=yaw0, target_angle1=yaw1,
                          step_clip=speed*u, tol=tolerance*u,
                          max_steps=min(count, robo.state().steps_left))
    print('paired', r.first.steps_used, r.first.reached, r.second.reached)
    return r

def jaws(closed, arm, count):
    if not active():
        return None
    r = robo.set_gripper(closed, arm=arm,
                         steps=min(count, robo.state().steps_left))
    print('jaws', arm, closed, r.steps_used, r.jaws_blocked)
    return r

def mid_y(s0, s1):
    separation = s0.grasp_point[1] - s1.grasp_point[1]
    return max(-0.8*u, min(-0.1*u, 0.32*u - separation))
