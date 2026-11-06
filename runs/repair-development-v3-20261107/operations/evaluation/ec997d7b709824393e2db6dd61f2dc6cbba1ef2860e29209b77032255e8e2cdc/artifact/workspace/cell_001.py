import math

u = 0.01 * robo.state(0).world_scale

def running():
    s = robo.state(0)
    return not (s.success or s.terminated or s.truncated) and s.steps_left > 0

def move_arm(point, jaw, arm, limit, pitch=None):
    if not running():
        return None
    allowance = min(limit, robo.state(0).steps_left)
    return robo.move_to(list(point), gripper=jaw, arm=arm,
                        target_pitch=pitch, step_clip=0.5*u,
                        max_steps=allowance)

def move_pair(point0, point1, limit, turn=True):
    if not running():
        return None
    angle = -math.pi/6 if turn else None
    allowance = min(limit, robo.state(0).steps_left)
    return robo.move_to_both(list(point0), -1.0, list(point1), 1.0,
                             target_angle0=angle, target_angle1=angle,
                             step_clip=0.5*u, max_steps=allowance)

def jaw_command(closed, arm, count):
    if not running():
        return None
    return robo.set_gripper(closed, arm=arm,
                            steps=min(count, robo.state(0).steps_left))
