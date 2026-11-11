import math

initial_state = robo.state()
u = 0.01 * initial_state.world_scale

def active():
    s = robo.state()
    return not s.terminated and not s.truncated and s.steps_left > 0

def distance(a, b):
    return math.sqrt(sum([(a[i] - b[i]) ** 2 for i in range(3)]))

def drive(point, jaw, speed, tolerance, allowance, angle=None):
    s = robo.state()
    if s.terminated or s.truncated or s.steps_left <= 0:
        return None
    count = min(int(allowance), s.steps_left)
    if count <= 0:
        return None
    return robo.move_to(list(point), gripper=jaw, target_yaw=angle,
                        tol=tolerance, step_clip=speed, max_steps=count)

def grip_command(closed, count):
    s = robo.state()
    if not s.terminated and not s.truncated and s.steps_left > 0:
        return robo.set_gripper(closed, steps=min(count, s.steps_left))
    return None

def nearest_grasp_angle(s):
    if s.object_yaw is None:
        return None
    current = s.tip_euler[2]
    return current + (s.object_yaw - current + math.pi / 2) % math.pi - math.pi / 2