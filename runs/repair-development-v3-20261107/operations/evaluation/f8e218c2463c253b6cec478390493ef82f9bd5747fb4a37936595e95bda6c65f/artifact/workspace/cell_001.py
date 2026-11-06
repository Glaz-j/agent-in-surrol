import math

handoff_pitch = -math.pi / 6.0

def active():
    s = robo.state(0)
    return not (s.success or s.terminated or s.truncated or robo.done) and s.steps_left > 0

def travel(label, target, grip, arm, limit, pitch=None):
    if not active():
        return None
    s = robo.state(arm)
    result = robo.move_to(list(target), gripper=grip, arm=arm,
                          target_pitch=pitch,
                          step_clip=0.5 * 0.01 * s.world_scale,
                          max_steps=min(limit, s.steps_left))
    print(label, result)
    return result

def jaw(label, closed, arm, count):
    if not active():
        return None
    result = robo.set_gripper(closed, arm=arm,
                              steps=min(count, robo.state(arm).steps_left))
    print(label, result)
    return result
