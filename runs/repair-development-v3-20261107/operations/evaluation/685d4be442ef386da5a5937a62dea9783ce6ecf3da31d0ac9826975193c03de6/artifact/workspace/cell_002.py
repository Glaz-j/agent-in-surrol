def transfer_block():
    s = robo.state()
    if not running():
        return
    if s.grasp_point is None or s.n_arms != 1:
        print('Expected a single-arm block grasp task; no motion issued.')
        return

    u = 0.01 * s.world_scale
    original_grasp = list(s.grasp_point)
    high = original_grasp[2] + 3.5 * u
    destination = list(s.place_point if s.place_point is not None else s.desired_goal)
    yaw = None
    if s.object_yaw is not None:
        current_yaw = s.tip_euler[2]
        yaw = current_yaw + (s.object_yaw - current_yaw + math.pi / 2) % math.pi - math.pi / 2

    print('PegTransfer plan: hover/align, exact descent, close, vertical lift, high carry, release.')
    print('Initial steps', s.steps_left, 'grasp', original_grasp, 'destination', destination, 'transport height', high)

    if not s.holding:
        hover = [original_grasp[0], original_grasp[1], original_grasp[2] + 2.5 * u]
        print('Hover and align')
        result = travel(hover, 1.0, 0.8 * u, 13, reserve=22,
                        angle=yaw, tolerance=0.06 * u)
        if not running():
            return
        if result is None or not result.reached:
            print('Hover incomplete; correcting position without spending more steps on rotation.')
            result = travel(hover, 1.0, 0.8 * u, 3, reserve=24,
                            tolerance=0.06 * u)
            if not running():
                return
            if result is None or not result.reached:
                print('No safe vertical approach established.')
                return

        print('Descend to the exact live grasp point')
        live = robo.state()
        if live.grasp_point is None:
            return
        grasp = list(live.grasp_point)
        high = grasp[2] + 3.5 * u
        result = travel(grasp, 1.0, 0.3 * u, 10, reserve=18)
        if not running():
            return
        if result is None or not result.reached:
            result = travel(grasp, 1.0, 0.3 * u, 2, reserve=18)
            if not running():
                return
            if result is None or not result.reached:
                print('Exact grasp approach did not converge; refusing to close above the block.')
                return

        print('Close, then lift before testing attachment')
        result = jaws(True, 4, reserve=12)
        if not running() or result is None:
            return
        current = robo.state()
        destination = list(current.place_point if current.place_point is not None else current.desired_goal)
        carry_steps = max(1, math.ceil(horizontal_distance(grasp, destination) / (0.8 * u)))
        result = travel([grasp[0], grasp[1], high], -1.0, 0.4 * u, 10,
                        reserve=6 + carry_steps)
        if not running():
            return
        current = robo.state()
        print('Post-lift holding', current.holding, 'steps remaining', current.steps_left)
        if not current.holding:
            print('Lift did not establish attachment; no empty-handed transport or speculative release.')
            return
        if result is None or not result.reached:
            if current.tip_pos[2] < grasp[2] + 2.5 * u:
                print('Insufficient vertical clearance for transport.')
                return
            high = current.tip_pos[2]
    else:
        high = s.tip_pos[2]

    if not running():
        return
    current = robo.state()
    destination = list(current.place_point if current.place_point is not None else current.desired_goal)
    target = [destination[0], destination[1], high]
    print('Carry above target peg with jaws closed')
    result = travel(target, -1.0, 0.8 * u, 50, reserve=6)
    if not running():
        return
    current = robo.state()
    if not current.holding:
        print('Attachment lost during transport.')
        return
    if result is None or not result.reached:
        if horizontal_distance(current.tip_pos, target) > 0.1 * u:
            print('Correct residual transport error while preserving settling time')
            result = travel(target, -1.0, 0.4 * u, 2, reserve=4)
            if not running():
                return
            current = robo.state()
        if horizontal_distance(current.tip_pos, target) > 0.2 * u:
            print('Transport failed to align over the target peg.')
            return

    print('Release at transport height; do not descend onto the peg')
    jaws(False, 6)
    if running():
        current = robo.state()
        if current.steps_left > 0:
            jaws(False, min(4, current.steps_left))


transfer_block()
final_state = robo.state()
print('Native result:', 'success', final_state.success,
      'truncated', final_state.truncated,
      'steps', final_state.step,
      'goal distance', final_state.goal_dist)
