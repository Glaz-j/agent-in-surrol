import math

def active():
    q = robo.state(0)
    return not q.terminated and not q.truncated and q.steps_left > 0

def equivalent_yaw(angle, current):
    if angle is None:
        return None
    return current + (angle - current + math.pi / 2) % math.pi - math.pi / 2

def travel(point, grip, arm, speed, limit, yaw=None):
    if not active():
        return None
    allowance = min(limit, robo.state(0).steps_left)
    result = robo.move_to(list(point), gripper=grip, arm=arm,
                          target_yaw=yaw, step_clip=speed,
                          max_steps=allowance)
    print('move', arm, result.reached, result.angle_reached, result.steps_used)
    return result

def jaws(closed, arm, count):
    if not active():
        return None
    result = robo.set_gripper(closed, arm=arm,
                              steps=min(count, robo.state(0).steps_left))
    print('jaws', arm, closed, result.jaws_blocked, result.grasp_constraint)
    return result

def source_grasp(unit, ceiling):
    q = robo.state(1)
    if q.grasp_point is None or not active():
        return False
    contact = list(q.grasp_point)
    angle = equivalent_yaw(q.object_yaw, q.tip_euler[2])
    descent = travel(contact, 1.0, 1, 0.5 * unit, 7, angle)
    if not active():
        return False
    if descent is None or not descent.reached:
        q = robo.state(1)
        contact = list(q.grasp_point)
        descent = travel(contact, 1.0, 1, 0.3 * unit, 3)
    if not active() or descent is None or not descent.reached:
        print('source approach incomplete')
        return False
    jaws(True, 1, 4)
    if not active():
        return False
    lift_height = min(contact[2] + 3.0 * unit, ceiling)
    lifted = travel([contact[0], contact[1], lift_height], -1.0,
                    1, 0.6 * unit, 7)
    if not active():
        return False
    q = robo.state(1)
    print('source lift', q.holding, q.steps_left)
    if q.holding and lifted is not None and not lifted.reached:
        travel([q.tip_pos[0], q.tip_pos[1], lift_height], -1.0,
               1, 0.6 * unit, 2)
    return robo.state(1).holding
