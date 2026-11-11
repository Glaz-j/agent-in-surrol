import math

initial_snapshot = robo.state()
unit = 0.01 * initial_snapshot.world_scale

def active():
    current = robo.state()
    return not current.success and not current.terminated and not current.truncated and current.steps_left > 0

def travel(target, grip_command, speed, tolerance, limit, angle=None, reserve=0):
    current = robo.state()
    allowance = min(limit, current.steps_left - reserve)
    if not active() or allowance <= 0:
        return None
    result = robo.move_to(list(target), gripper=grip_command,
                          target_yaw=angle, step_clip=speed,
                          tol=tolerance, max_steps=allowance)
    print('move', robo.state().step, result.reached, result.final_dist)
    return result

def jaws(closed, count):
    current = robo.state()
    if active():
        result = robo.set_gripper(closed, steps=min(count, current.steps_left))
        print('jaws', robo.state().step, closed, result.grasp_constraint)

def grasp_yaw(snapshot):
    if snapshot.object_yaw is None:
        return None
    present = snapshot.tip_euler[2]
    difference = (snapshot.object_yaw - present + math.pi / 2.0) % math.pi - math.pi / 2.0
    return present + difference