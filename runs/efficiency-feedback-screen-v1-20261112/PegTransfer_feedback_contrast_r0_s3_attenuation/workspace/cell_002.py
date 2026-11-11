def run_peg_transfer():
    initial = robo.state()
    unit = 0.01 * initial.world_scale
    precise = 0.02 * unit
    if initial.grasp_point is None or not peg_running():
        return
    high = min(initial.grasp_point[2] + 3.5 * unit,
               0.745 * initial.world_scale - 0.04 * unit)

    for attempt in range(2):
        if not peg_running():
            return
        observation = robo.state()
        if not observation.holding:
            if attempt > 0 and observation.steps_left < 22:
                return
            if observation.grasp_point is None:
                return
            grasp = list(observation.grasp_point)
            high = min(grasp[2] + 3.5 * unit,
                       0.745 * observation.world_scale - 0.04 * unit)
            yaw = None
            if observation.object_yaw is not None:
                current_yaw = observation.tip_euler[2]
                yaw = current_yaw + ((observation.object_yaw - current_yaw + math.pi / 2) % math.pi - math.pi / 2)

            # Stay above the block during lateral approach; rotate en route.
            hover = [grasp[0], grasp[1], grasp[2] + 1.5 * unit]
            arrival = peg_move(hover, 1.0, unit, 0.06 * unit,
                               angle=yaw, limit=20, reserve=14)
            peg_report('hover')
            if not peg_running():
                return
            if arrival is None:
                return
            if not arrival.reached:
                # A rotation stall is not proof of positional arrival.
                arrival = peg_move(hover, 1.0, unit, 0.06 * unit,
                                   limit=5, reserve=14)
                if arrival is None or not arrival.reached:
                    return

            descent = peg_move(grasp, 1.0, 0.3 * unit, precise,
                               angle=yaw, limit=12, reserve=10)
            if not peg_running():
                return
            if descent is None or not descent.reached:
                return
            peg_jaws(True, 4)
            if not peg_running():
                return
            lifted = peg_move([grasp[0], grasp[1], high], -1.0,
                              0.4 * unit, 0.04 * unit, limit=12, reserve=6)
            peg_report('lift')
            if not peg_running():
                return
            observation = robo.state()
            if not observation.holding:
                # Re-observe the object on the next attempt, never reuse its old pose.
                continue
            if lifted is None:
                return
            if not lifted.reached:
                # Do not carry sideways until the block has cleared the source peg.
                lifted = peg_move([grasp[0], grasp[1], high], -1.0,
                                  0.4 * unit, 0.04 * unit, limit=5, reserve=3)
                if lifted is None or not lifted.reached:
                    return

        if not peg_running():
            return
        observation = robo.state()
        if not observation.holding:
            continue
        placement = observation.place_point
        if placement is None:
            placement = observation.desired_goal
        destination = [placement[0], placement[1], high]
        transport = peg_move(destination, -1.0, 0.8 * unit, precise, reserve=6)
        peg_report('transport')
        if not peg_running():
            return
        if not robo.state().holding:
            continue
        if transport is None or not transport.reached:
            # Spend spare settling allowance on finishing the actual traverse.
            transport = peg_move(destination, -1.0, 0.8 * unit, precise, reserve=2)
        if not peg_running():
            return
        if not robo.state().holding:
            continue
        if transport is None or not transport.reached:
            peg_report('placement_not_reached_no_release')
            return

        # Peg placement requires a release at clearance height, not a descent.
        peg_jaws(False, 6)
        peg_report('release')
        if not peg_running():
            return
        peg_jaws(False, 4)
        if not peg_running():
            return
        if robo.state().steps_left < 22:
            # Permit remaining settling time without moving or knocking the block.
            while peg_running():
                peg_jaws(False, 6)
            return

run_peg_transfer()
peg_report('final')