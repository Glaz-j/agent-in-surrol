import math

initial = robo.state(0)
unit = 0.01 * initial.world_scale
ceiling = 0.745 * initial.world_scale

def active():
    s = robo.state(0)
    return not s.terminated and not s.truncated and s.steps_left > 0

def aligned(yaw, current):
    return current + (yaw - current + math.pi / 2) % math.pi - math.pi / 2

def travel(point, jaw, arm, speed, limit, yaw=None):
    if not active():
        return None
    allowance = min(limit, robo.state(0).steps_left)
    if allowance < 1:
        return None
    return robo.move_to(list(point), jaw, arm=arm, target_yaw=yaw,
                        step_clip=speed * unit, max_steps=allowance)

def together(p0, j0, p1, j1, speed, limit, a0=None, a1=None):
    if not active():
        return None
    allowance = min(limit, robo.state(0).steps_left)
    if allowance < 1:
        return None
    return robo.move_to_both(list(p0), j0, list(p1), j1,
                             target_angle0=a0, target_angle1=a1,
                             step_clip=speed * unit, max_steps=allowance)

def jaws(closed, arm, count):
    if active():
        return robo.set_gripper(closed, arm=arm,
                                steps=min(count, robo.state(0).steps_left))
    return None

def transfer():
    s0 = robo.state(0)
    s1 = robo.state(1)
    if s0.grasp_point is None or s1.grasp_point is None:
        print('Missing grasp geometry; no motion planned')
        return
    g0 = list(s0.grasp_point)
    g1 = list(s1.grasp_point)
    mid_y = -0.5 * unit
    receiving_y = max(0.0, min(5.0 * unit, g0[1] + mid_y - g1[1]))
    hover0 = [g0[0], receiving_y, ceiling]
    hover1 = [g1[0], g1[1], min(ceiling, g1[2] + 2.0 * unit)]
    a0 = aligned(s0.object_yaw, s0.tip_euler[2])
    a1 = aligned(s1.object_yaw, s1.tip_euler[2])
    approach = together(hover0, 1, hover1, 1, 1.0, 10, a0, a1)
    print('Approach', approach)
    if approach is None or not active():
        return
    if not approach.second.reached:
        correction = travel(hover1, 1, 1, 1.0, 3)
        if correction is None or not correction.reached:
            return

    acquired = False
    carry_z = min(ceiling, g1[2] + 3.0 * unit)
    for attempt in range(2):
        if not active():
            return
        if attempt > 0:
            if robo.state(0).steps_left < 30:
                print('Insufficient budget for a second pickup and delivery')
                return
            retry_state = robo.state(1)
            retry_g = retry_state.grasp_point
            retry_hover = [retry_g[0], retry_g[1], retry_state.tip_pos[2]]
            retry_angle = aligned(retry_state.object_yaw, retry_state.tip_euler[2])
            retry_move = travel(retry_hover, 1, 1, 1.0, 3, retry_angle)
            if retry_move is None or not retry_move.reached:
                return
        pickup = robo.state(1)
        g1 = list(pickup.grasp_point)
        carry_z = min(ceiling, g1[2] + 3.0 * unit)
        angle = aligned(pickup.object_yaw, pickup.tip_euler[2])
        descent = travel(g1, 1, 1, 0.5, 8, angle)
        print('Source descent', attempt, descent)
        if descent is None or not active():
            return
        live = robo.state(1)
        live_g = list(live.grasp_point)
        residual = math.sqrt(sum([(live.tip_pos[k] - live_g[k]) ** 2 for k in range(3)]))
        live_angle = aligned(live.object_yaw, live.tip_euler[2])
        angle_error = abs(live_angle - live.tip_euler[2])
        if not descent.reached or residual > 0.02 * unit or (descent.angle_reached and angle_error > 0.06):
            correction_angle = live_angle if descent.angle_reached else None
            correction = travel(live_g, 1, 1, 0.3, 3, correction_angle)
            print('Source fine correction', correction)
            if correction is None or not correction.reached:
                return
            g1 = live_g
            carry_z = min(ceiling, g1[2] + 3.0 * unit)
        jaws(True, 1, 4 if attempt == 0 else 3)
        lifted = travel([g1[0], g1[1], carry_z], -1, 1, 0.7, 6)
        if lifted is None or not active():
            return
        acquired = robo.state(1).holding
        print('Source lift', lifted.reached, 'holding', acquired, 'remaining', robo.state(0).steps_left)
        if acquired:
            break
    if not acquired or not active():
        return

    source = robo.state(1)
    receiver = robo.state(0)
    source_target = [source.tip_pos[0], mid_y, carry_z]
    predicted = [receiver.grasp_point[0],
                 receiver.grasp_point[1] + mid_y - source.tip_pos[1], ceiling]
    predicted[1] = max(0.0, min(5.0 * unit, predicted[1]))
    receive_angle = aligned(receiver.object_yaw, receiver.tip_euler[2])
    carried = together(predicted, 1, source_target, -1, 0.7, 9, receive_angle)
    print('Midline carry', carried)
    if carried is None or not active() or not robo.state(1).holding:
        return
    if not carried.second.reached:
        return

    receiver = robo.state(0)
    handoff = list(receiver.grasp_point)
    receive_angle = aligned(receiver.object_yaw, receiver.tip_euler[2])
    corrected = travel([handoff[0], handoff[1], ceiling], 1, 0, 1.0, 4, receive_angle)
    if corrected is None or not corrected.reached or not active():
        return
    handoff = list(robo.state(0).grasp_point)
    inserted = travel(handoff, 1, 0, 0.4, 5)
    print('Receiver descent', inserted)
    if inserted is None or not inserted.reached or not active():
        return
    if not robo.state(1).holding:
        print('Source lost grasp before handoff')
        return
    jaws(True, 0, 3)
    jaws(False, 1, 2)
    if not active():
        return
    retreat_state = robo.state(1)
    retreat = travel([retreat_state.tip_pos[0], retreat_state.tip_pos[1], ceiling], 1, 1, 1.0, 3)
    if not active():
        return
    receiver = robo.state(0)
    print('Handoff verified', receiver.holding, 'remaining', receiver.steps_left)
    if not receiver.holding:
        return
    if retreat is None or not retreat.reached:
        return

    destination = receiver.place_point
    if destination is None:
        destination = receiver.desired_goal
    target = [destination[0], destination[1], receiver.tip_pos[2]]
    delivered = travel(target, -1, 0, 0.7, min(12, receiver.steps_left - 2))
    print('Delivery', delivered)
    if delivered is None or not active():
        return
    if not robo.state(0).holding:
        return
    if not delivered.reached:
        return
    live = robo.state(0)
    destination = live.place_point
    if destination is not None and live.steps_left > 3:
        error_xy = math.hypot(destination[0] - live.tip_pos[0], destination[1] - live.tip_pos[1])
        if error_xy > 0.04 * unit:
            adjusted = travel([destination[0], destination[1], live.tip_pos[2]], -1, 0, 0.4,
                              min(3, live.steps_left - 2))
            if adjusted is None or not adjusted.reached:
                return
    jaws(False, 0, 6)
    if active():
        jaws(False, 0, min(4, robo.state(0).steps_left))

transfer()
result_state = robo.state(0)
print('Native result', result_state.success, 'distance', result_state.goal_dist,
      'steps', result_state.step, 'remaining', result_state.steps_left)
