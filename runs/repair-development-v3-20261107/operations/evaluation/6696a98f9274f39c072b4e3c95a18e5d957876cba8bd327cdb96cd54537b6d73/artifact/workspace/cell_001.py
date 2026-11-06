import math

initial0 = robo.state(arm=0)
u = 0.01 * initial0.world_scale
receiver_offset = 0.0008 * initial0.world_scale
handoff_pitch = -math.pi / 6.0

def active():
    s = robo.state()
    return not s.terminated and not s.truncated and s.steps_left > 0

def move_arm(point, jaw, arm, limit, pitch=None):
    if not active():
        return None
    allowance = min(limit, robo.state().steps_left)
    return robo.move_to(list(point), gripper=jaw, arm=arm,
                        target_pitch=pitch, step_clip=0.5*u,
                        max_steps=allowance)

def move_pair(point0, jaw0, point1, jaw1, limit):
    if not active():
        return None
    return robo.move_to_both(list(point0), jaw0, list(point1), jaw1,
                             target_angle0=handoff_pitch,
                             target_angle1=handoff_pitch,
                             step_clip=0.5*u,
                             max_steps=min(limit, robo.state().steps_left))

def grip_arm(closed, arm, count):
    if not active():
        return None
    return robo.set_gripper(closed, arm=arm,
                            steps=min(count, robo.state().steps_left))

def report(label):
    a = robo.state(arm=0)
    b = robo.state(arm=1)
    print(label, 'step', a.step, 'remaining', a.steps_left,
          'holding', a.holding, b.holding, 'distance', b.goal_dist,
          'success', b.success)