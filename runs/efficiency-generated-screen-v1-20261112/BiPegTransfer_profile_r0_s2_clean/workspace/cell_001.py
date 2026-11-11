import math

def running():
    q = robo.state(0)
    return not q.terminated and not q.truncated and q.steps_left > 0

def tip_move(xyz, grip_value, which, speed, limit, angle=None, tolerance=None):
    q = robo.state(which)
    if q.terminated or q.truncated or q.steps_left <= 0:
        return None
    if tolerance is None:
        tolerance = 0.0002 * q.world_scale
    return robo.move_to(list(xyz), gripper=grip_value, arm=which,
                        target_yaw=angle, step_clip=speed, tol=tolerance,
                        max_steps=min(limit, q.steps_left))

def jaw_command(closed, which, count):
    q = robo.state(which)
    if q.terminated or q.truncated or q.steps_left <= 0:
        return None
    return robo.set_gripper(closed, arm=which, steps=min(count, q.steps_left))

def phase(label):
    a = robo.state(0)
    b = robo.state(1)
    print(label, 'step', a.step, 'remaining', a.steps_left,
          'holding', a.holding, b.holding, 'distance', a.goal_dist)
