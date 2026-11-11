import math


def active():
    q = robo.state()
    return not (q.success or q.terminated or q.truncated) and q.steps_left > 0


def travel(point, grip, speed, limit, tolerance, angle=None):
    if not active() or limit < 1:
        return None
    allowance = min(int(limit), robo.state().steps_left)
    return robo.move_to(list(point), gripper=grip, target_yaw=angle,
                        step_clip=speed, tol=tolerance, max_steps=allowance)


def jaws(closed, count):
    if active():
        return robo.set_gripper(closed, steps=min(count, robo.state().steps_left))
    return None


def run_transfer():
    initial = robo.state()
    u = 0.01 * initial.world_scale
    fine = 0.02 * u
    high = None
    secured = False

    for attempt in range(2):
        if not active():
            return
        q = robo.state()
        if q.grasp_point is None:
            print('No public grasp point available')
            return
        g = list(q.grasp_point)
        high = min(g[2] + 3.5 * u, 0.745 * q.world_scale)
        if q.holding:
            secured = True
            break
        angle = None
        if q.object_yaw is not None:
            current = q.tip_euler[2]
            angle = current + (q.object_yaw - current + math.pi / 2) % math.pi - math.pi / 2
        hover = [g[0], g[1], min(g[2] + 1.5 * u, high)]
        approach = travel(hover, 1.0, u, 20, 0.04 * u, angle)
        if not active():
            return
        if approach is not None and not approach.reached:
            approach = travel(hover, 1.0, u, 5, 0.04 * u)
        if not active():
            return
        if approach is None or not approach.reached:
            print('Hover not reached; refusing an unaligned descent', robo.state().step)
            return
        print('Hover', robo.state().step)

        descent = travel(g, 1.0, 0.3 * u, 10, fine, angle)
        if not active():
            return
        if descent is not None and not descent.reached:
            descent = travel(g, 1.0, 0.3 * u, 4, fine)
        if not active():
            return
        if descent is None or not descent.reached:
            print('Grasp point not reached', robo.state().step)
            return
        jaws(True, 4)
        if not active():
            return
        lift = travel([g[0], g[1], high], -1.0, 0.4 * u, 12, fine)
        if not active():
            return
        if lift is not None and not lift.reached:
            lift = travel([g[0], g[1], high], -1.0, 0.4 * u, 4, fine)
        if not active():
            return
        q = robo.state()
        print('Lift', q.step, 'holding', q.holding)
        if q.holding and lift is not None and lift.reached:
            secured = True
            break
        if q.holding:
            print('Lift clearance not reached; retaining grip')
            return
        if attempt == 0 and q.steps_left >= 22:
            jaws(False, 2)
        else:
            print('Grasp not secured', q.steps_left)
            return

    if not secured or not active():
        return
    q = robo.state()
    p = q.place_point if q.place_point is not None else q.desired_goal
    destination = [p[0], p[1], high]
    # Preserve the successful carrying speed; allocate enough steps for the
    # observed distance, reserving time to release rather than imposing nine.
    delivery = travel(destination, -1.0, 0.8 * u,
                      max(1, q.steps_left - 4), fine)
    if not active():
        return
    if delivery is not None and not delivery.reached:
        # Arrival takes precedence over a long settling allowance. Release
        # often succeeds on its first step, but a short delivery never does.
        delivery = travel(destination, -1.0, 0.8 * u,
                          max(0, robo.state().steps_left - 1), fine)
    if not active():
        return
    q = robo.state()
    if delivery is None or not delivery.reached or not q.holding:
        print('Delivery not verified; no premature release', q.step, q.goal_dist)
        return
    print('Over target peg', q.step)
    jaws(False, 6)
    # Allow settling only while the native episode remains active.
    for settle in range(2):
        if not active():
            break
        jaws(False, 4)
    q = robo.state()
    print('Result', q.success, 'steps', q.step, 'goal distance', q.goal_dist)
