def transfer_block():
    initial = robo.state()
    u = 0.01 * initial.world_scale
    precise = 0.02 * u
    high = None

    for attempt in range(2):
        if not active():
            return
        if attempt > 0:
            if robo.state().steps_left < 24:
                print('Insufficient time for a safe second pickup', robo.state())
                return
            jaws(False, 2)
        if not active():
            return
        q = robo.state()
        if q.grasp_point is None:
            return
        g = list(q.grasp_point)
        high = min(g[2] + 3.5 * u, 0.745 * q.world_scale)
        angle = None
        if q.object_yaw is not None:
            current = q.tip_euler[2]
            angle = current + (q.object_yaw - current + math.pi / 2) % math.pi - math.pi / 2

        # A shorter vertical final approach saves travel, while retaining
        # clearance above the block and a slow, exact grasp descent.
        hover = [g[0], g[1], min(g[2] + 1.2 * u, high)]
        result = travel(hover, 1.0, u, 0.04 * u, 22, angle)
        print('Approach', result)
        if not active():
            return
        if result is None:
            return
        if not result.reached:
            # A lower hover can avoid an upper-workspace stall; do not
            # descend diagonally from an unverified lateral position.
            hover = [g[0], g[1], g[2] + 0.8 * u]
            result = travel(hover, 1.0, 0.6 * u, precise, 6, angle)
            if not active():
                return
            if result is None or not result.reached:
                return

        q = robo.state()
        if q.grasp_point is not None:
            g = list(q.grasp_point)
        high = min(g[2] + 3.5 * u, 0.745 * q.world_scale)
        result = travel(g, 1.0, 0.3 * u, precise, 9, angle)
        print('Grasp approach', result)
        if not active():
            return
        if result is None:
            return
        if not result.reached:
            result = travel(g, 1.0, 0.2 * u, precise, 4)
            if not active():
                return
            if result is None or not result.reached:
                return

        print('Close', jaws(True, 4))
        if not active():
            return
        lift = [g[0], g[1], high]
        result = travel(lift, -1.0, 0.4 * u, precise, 12)
        print('Straight lift', result)
        if not active():
            return
        q = robo.state()
        if q.holding:
            if result is None:
                return
            if not result.reached:
                result = travel(lift, -1.0, 0.4 * u, precise, 5)
                if not active():
                    return
                if result is None or not result.reached:
                    return
            break
        print('Pickup did not attach; considering retry', q.steps_left)

    if not active():
        return
    q = robo.state()
    if not q.holding or high is None:
        return
    destination = q.place_point
    if destination is None:
        destination = q.desired_goal
    target = [destination[0], destination[1], high]
    # Keep the original reliable carry speed, but give a long crossing
    # all available steps except the normal six-step release/settle.
    result = travel(target, -1.0, 0.8 * u, precise, q.steps_left - 6)
    print('Carry', result)
    if not active():
        return
    if result is None:
        return
    if not result.reached:
        # Prefer finishing the crossing to opening over the wrong peg.
        result = travel(target, -1.0, 0.8 * u, precise,
                        robo.state().steps_left - 3)
        print('Complete crossing', result)
        if not active():
            return
        if result is None or not result.reached:
            return
    if not robo.state().holding:
        print('Attachment lost before placement', robo.state())
        return

    # PegTransfer must drop from transport height, never descend onto
    # the target peg. Native success, not tool arrival, ends the program.
    print('Release and settle', jaws(False, 6))
    for settling in range(3):
        if not active():
            break
        print('Additional settling', jaws(False, 2))
    print('Final native state', robo.state())


transfer_block()
