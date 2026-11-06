import math

u = 0.01 * robo.world_scale
ceiling = 0.745 * robo.world_scale

def running():
    s = robo.state()
    return not (robo.done or s.terminated or s.truncated) and s.steps_left > 0

def grasp_yaw(s):
    if s.object_yaw is None:
        return None
    current = s.tip_euler[2]
    return current + (s.object_yaw - current + math.pi / 2.0) % math.pi - math.pi / 2.0

def travel(label, point, grip, arm, speed, limit, yaw=None, tolerance=None, reserve=0):
    if not running():
        return None
    allowance = min(limit, robo.state().steps_left - reserve)
    if allowance <= 0:
        return None
    if tolerance is None:
        tolerance = 0.02 * u
    result = robo.move_to(list(point), gripper=grip, arm=arm,
                          target_yaw=yaw, step_clip=speed * u,
                          tol=tolerance, max_steps=allowance)
    print(label, 'reached', result.reached, 'distance', result.final_dist,
          'remaining', robo.state().steps_left)
    return result

def jaws(label, closed, arm, count):
    if not running():
        return None
    result = robo.set_gripper(closed, arm=arm,
                              steps=min(count, robo.state().steps_left))
    print(label, 'blocked', result.jaws_blocked,
          'holding', robo.state(arm).holding,
          'remaining', robo.state().steps_left)
    return result

def precise(label, point, grip, arm, speed, limit, reserve=0):
    result = travel(label, point, grip, arm, speed, limit, reserve=reserve)
    if result is None:
        return False
    if result.reached:
        return True
    if running() and result.final_dist < 0.4 * u and robo.state().steps_left > reserve + 1:
        result = travel(label + ' refinement', point, grip, arm, speed, 2,
                        reserve=reserve)
        return result is not None and result.reached
    return False