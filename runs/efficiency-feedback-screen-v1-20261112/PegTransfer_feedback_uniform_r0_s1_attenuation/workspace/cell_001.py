import math


def peg_active():
    s = robo.state()
    return not (s.success or s.terminated or s.truncated) and s.steps_left > 0


def peg_move(label, xyz, grip, speed, tolerance, yaw=None, reserve=0):
    s = robo.state()
    if s.success or s.terminated or s.truncated or s.steps_left <= reserve:
        return None
    result = robo.move_to(
        list(xyz), gripper=grip, target_yaw=yaw,
        step_clip=speed, tol=tolerance,
        max_steps=min(40, s.steps_left - reserve)
    )
    print(label, 'steps', result.steps_used, 'reached', result.reached,
          'residual', result.final_dist)
    return result


def peg_grip(closed, count):
    if peg_active():
        result = robo.set_gripper(closed, steps=min(count, robo.state().steps_left))
        print('jaw', closed, 'steps', result.steps_used,
              'blocked', result.jaws_blocked)


def transfer_peg():
    initial = robo.state()
    u = 0.01 * initial.world_scale
    fine = 0.02 * u
    high = None
    acquired = initial.holding
    if acquired:
        high = initial.tip_pos[2]

    for attempt in range(2):
        if acquired or not peg_active():
            break
        s = robo.state()
        if s.grasp_point is None:
            print('No public grasp point available')
            return
        if attempt > 0:
            if s.steps_left < 22:
                break
            peg_grip(False, 2)
            if not peg_active():
                return
            s = robo.state()
        g = list(s.grasp_point)
        # Freeze the original resting height: the live grasp link rises later.
        high = g[2] + 3.5 * u
        yaw = None
        if s.object_yaw is not None:
            current = s.tip_euler[2]
            yaw = current + ((s.object_yaw - current + math.pi / 2) % math.pi - math.pi / 2)
        hover = [g[0], g[1], g[2] + 1.5 * u]
        arrival = peg_move('hover and align', hover, 1.0, u, 0.04 * u, yaw, 18)
        if not peg_active():
            return
        if arrival is None:
            return
        if not arrival.reached:
            # A rotation stall must not be confused with position arrival.
            arrival = peg_move('complete hover position', hover, 1.0, u, 0.04 * u, None, 16)
            if not peg_active():
                return
            if arrival is None or not arrival.reached:
                print('Hover remains unreachable; not closing away from the object')
                return
        # Refresh the grasp location after approach, but never descend below it.
        s = robo.state()
        if s.grasp_point is None:
            return
        g = list(s.grasp_point)
        high = g[2] + 3.5 * u
        arrival = peg_move('fine grasp descent', g, 1.0, 0.3 * u, fine, None, 12)
        if not peg_active():
            return
        if arrival is None or not arrival.reached:
            print('Grasp position not reached')
            continue
        peg_grip(True, 4)
        if not peg_active():
            return
        peg_move('straight lift', [g[0], g[1], high], -1.0, 0.4 * u, fine, None, 3)
        if not peg_active():
            return
        s = robo.state()
        acquired = s.holding
        print('lift verified', acquired, 'remaining', s.steps_left)

    if not peg_active() or not acquired:
        print('No verified grasp for delivery')
        return

    s = robo.state()
    # Finish vertical clearance before any lateral transport.
    if s.tip_pos[2] < high - fine:
        clearance = peg_move('finish clearance', [s.tip_pos[0], s.tip_pos[1], high],
                             -1.0, 0.4 * u, fine, None, 2)
        if not peg_active():
            return
        if clearance is None or not clearance.reached:
            print('Insufficient vertical clearance')
            return
    s = robo.state()
    if not s.holding:
        print('Grasp lost before transport')
        return
    p = s.place_point if s.place_point is not None else s.desired_goal
    target = [p[0], p[1], high]
    delivery = peg_move('elevated transport', target, -1.0, 0.8 * u, fine, None, 2)
    if not peg_active():
        return
    if delivery is None:
        return
    if not delivery.reached and robo.state().steps_left > 1:
        # Use the remaining horizon for positioning, not a premature drop.
        delivery = peg_move('finish delivery', target, -1.0, 0.8 * u, fine, None, 1)
    if not peg_active():
        return
    if delivery is None or not delivery.reached:
        print('Delivery not reached; refusing an off-target release')
        return
    if not robo.state().holding:
        print('Object lost during delivery')
        return
    # This is a fixture task: do not descend onto the destination peg.
    peg_grip(False, 6)
    if peg_active():
        # Allow additional settling only if the native predicate still needs it.
        peg_grip(False, min(6, robo.state().steps_left))


transfer_peg()
result_state = robo.state()
print('Native success', result_state.success, 'steps', result_state.step,
      'remaining', result_state.steps_left, 'goal distance', result_state.goal_dist)
