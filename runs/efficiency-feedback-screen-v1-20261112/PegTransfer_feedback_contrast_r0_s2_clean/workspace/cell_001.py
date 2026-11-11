import math


def peg_running():
    observation = robo.state()
    return not (observation.success or observation.terminated or observation.truncated) and observation.steps_left > 0


def peg_move(position, grip, speed, tolerance, angle=None, limit=40, reserve=0):
    observation = robo.state()
    allowance = min(limit, observation.steps_left - reserve)
    if not peg_running() or allowance <= 0:
        return None
    return robo.move_to(
        [float(position[0]), float(position[1]), float(position[2])],
        gripper=grip, target_yaw=angle,
        step_clip=speed, tol=tolerance, max_steps=allowance)


def peg_jaws(closed, count):
    observation = robo.state()
    if peg_running():
        return robo.set_gripper(closed, steps=min(count, observation.steps_left))
    return None


def peg_report(phase):
    observation = robo.state()
    print(phase, 'step', observation.step, 'remaining', observation.steps_left,
          'holding', observation.holding, 'goal_distance', observation.goal_dist,
          'success', observation.success)
