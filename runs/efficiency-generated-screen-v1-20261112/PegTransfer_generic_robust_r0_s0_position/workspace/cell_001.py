import math


def active():
    s = robo.state()
    return not (s.success or s.terminated or s.truncated) and s.steps_left > 0


def travel(target, grip, speed, tolerance, reserve, angle=None):
    s = robo.state()
    available = s.steps_left - reserve
    if not active() or available <= 0:
        return None
    distance = math.sqrt(sum([(target[i] - s.tip_pos[i]) ** 2 for i in range(3)]))
    allowance = max(5, int(math.ceil(distance / speed)) + 5)
    return robo.move_to(list(target), gripper=grip, target_yaw=angle,
                        tol=tolerance, step_clip=speed,
                        max_steps=min(40, available, allowance))


def transfer_block():
    initial = robo.state()
    u = 0.01 * initial.world_scale
    fine = 0.02 * u
    for attempt in range(2):
        if not active():
            return
        s = robo.state()
        if attempt > 0 and s.steps_left < 22:
            break
        if s.grasp_point is None:
            return
        g = list(s.grasp_point)
        high = g[2] + 3.5 * u
        yaw = None
        if s.object_yaw is not None:
            yaw = s.tip_euler[2] + ((s.object_yaw - s.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2)
        hover = [g[0], g[1], g[2] + 1.5 * u]
        print('Approach', attempt, 'remaining', s.steps_left)
        approach = travel(hover, 1.0, u, 0.05 * u, 22, yaw)
        if not active():
            return
        if approach is None:
            break
        if not approach.reached:
            approach = travel(hover, 1.0, u, 0.05 * u, 19)
            if not active():
                return
            if approach is None or not approach.reached:
                break
        s = robo.state()
        if s.grasp_point is None:
            break
        g = list(s.grasp_point)
        high = g[2] + 3.5 * u
        # Keep the final contact approach slow and exact. Rotation was done aloft.
        descent = travel(g, 1.0, 0.3 * u, fine, 17)
        if not active():
            return
        if descent is None or not descent.reached:
            break
        print('Close', robo.state().step)
        robo.set_gripper(True, steps=min(4, robo.state().steps_left))
        if not active():
            return
        s = robo.state()
        lift_target = [s.tip_pos[0], s.tip_pos[1], high]
        lift = travel(lift_target, -1.0, 0.4 * u, fine, 7)
        if not active():
            return
        s = robo.state()
        print('Lift', s.step, 'holding', s.holding)
        if not s.holding:
            # A closed jaw alone is not proof of attachment. Retry from live geometry.
            if s.steps_left >= 24:
                robo.set_gripper(False, steps=2)
                continue
            break
        if lift is None or not lift.reached:
            lift = travel(lift_target, -1.0, 0.4 * u, fine, 6)
            if not active():
                return
            if lift is None or not lift.reached:
                break
        s = robo.state()
        if not s.holding:
            continue
        p = s.place_point if s.place_point is not None else s.desired_goal
        destination = [p[0], p[1], high]
        print('Carry', s.step, 'remaining', s.steps_left)
        carry = travel(destination, -1.0, 0.8 * u, fine, 6)
        if not active():
            return
        # Unlike the parent, do not release a block whose traverse was cut short.
        if carry is not None and not carry.reached and robo.state().holding:
            carry = travel(destination, -1.0, 0.8 * u, fine, 2)
            if not active():
                return
        s = robo.state()
        if carry is None or not carry.reached:
            break
        if not s.holding:
            continue
        print('Release above target peg', s.step)
        robo.set_gripper(False, steps=min(6, s.steps_left))
        if not active():
            return
        # An unsuccessful release may be recovered by the second live-observation attempt.
    # Permit passive settling after a release; never open a still-held block off target.
    for settling in range(13):
        if not active():
            return
        s = robo.state()
        if s.holding:
            return
        robo.set_gripper(False, steps=min(4, s.steps_left))


transfer_block()
result = robo.state()
print('Native result:', result.success, 'steps:', result.step, 'remaining:', result.steps_left, 'goal distance:', result.goal_dist)
