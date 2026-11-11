import math

initial_observation = robo.state()
unit = 0.01 * initial_observation.world_scale

def running():
    observation = robo.state()
    return not observation.success and not observation.truncated and observation.steps_left > 0

def nearest_grasp_yaw(observation):
    if observation.object_yaw is None:
        return None
    current = observation.tip_euler[2]
    delta = (observation.object_yaw - current + math.pi / 2.0) % math.pi - math.pi / 2.0
    return current + delta

def motion(label, destination, grip, speed, tolerance, allowance, yaw=None):
    observation = robo.state()
    if observation.success or observation.truncated or observation.steps_left <= 0:
        return None
    result = robo.move_to(list(destination), gripper=grip,
                          target_yaw=yaw, step_clip=speed,
                          tol=tolerance,
                          max_steps=min(allowance, observation.steps_left))
    print(label, 'actions', result.steps_used, 'reached', result.reached,
          'aligned', result.angle_reached, 'holding', robo.state().holding)
    return result

def jaw_command(close_jaws, count):
    observation = robo.state()
    if not observation.success and not observation.truncated and observation.steps_left > 0:
        result = robo.set_gripper(close_jaws, steps=min(count, observation.steps_left))
        print('jaw', close_jaws, 'actions', result.steps_used, 'blocked', result.jaws_blocked)
