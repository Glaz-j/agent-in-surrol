import math

u = 0.01 * robo.state().world_scale

def active():
    s = robo.state()
    return not (s.success or s.terminated or s.truncated) and s.steps_left > 0

def motion(label, point, jaw, speed, allowance, tolerance, yaw=None):
    if not active():
        return None
    result = robo.move_to(list(point), gripper=jaw, target_yaw=yaw,
                          step_clip=speed*u, tol=tolerance*u,
                          max_steps=min(allowance, robo.state().steps_left))
    print(label, 'steps', result.steps_used, 'reached', result.reached,
          'angle', result.angle_reached, 'holding', robo.state().holding,
          'goal distance', robo.state().goal_dist)
    return result

def jaws(closed, count):
    if active():
        result = robo.set_gripper(closed, steps=min(count, robo.state().steps_left))
        print('close' if closed else 'reopen', result.steps_used,
              'blocked', result.jaws_blocked)

def aligned_yaw(s):
    if s.object_yaw is None:
        return None
    current = s.tip_euler[2]
    return current + (s.object_yaw-current+math.pi/2) % math.pi - math.pi/2
