import math


def active():
    s = robo.state(0)
    return not (s.success or s.terminated or s.truncated) and s.steps_left > 0


def motion(point, jaw, arm, count, pitch=None):
    if not active():
        return None
    s = robo.state(arm)
    return robo.move_to(list(point), gripper=jaw, arm=arm,
                        target_pitch=pitch,
                        step_clip=0.5 * 0.01 * s.world_scale,
                        max_steps=min(count, s.steps_left))


def jaws(closed, arm, count):
    if not active():
        return None
    return robo.set_gripper(closed, arm=arm,
                            steps=min(count, robo.state(arm).steps_left))
