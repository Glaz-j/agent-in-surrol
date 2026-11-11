def complete_transfer():
    s0, s1 = (robo.state(0), robo.state(1))
    u = 0.01 * s1.world_scale
    initial_grasp = np.array(s1.grasp_point, dtype=float)
    carry_z = min(initial_grasp[2] + 3 * u, 0.745 * s1.world_scale)
    if not s1.holding and (not s0.holding):
        pickup = initial_grasp.copy()
        pickup[1] = max(pickup[1], -0.0496 * s1.world_scale)
        result = move(pickup, 1, 1, 4, 0.4 * u)
        if not active():
            return
        live = robo.state(1)
        if np.linalg.norm(np.array(live.tip_pos) - pickup) > 0.012:
            print('Approach still obstructed; try the equivalent jaw orientation.')
            result = move(pickup, 1, 1, 4, 0.4 * u, target_yaw=live.object_yaw - math.pi)
        live = robo.state(1)
        if np.linalg.norm(np.array(live.tip_pos) - np.array(live.grasp_point)) > 0.018:
            print('Pickup not reached; refusing empty-grasp transport.', live)
            return
        jaw(True, 1, 3)
        p = np.array(robo.state(1).tip_pos)
        p[2] = carry_z
        move(p, -1, 1, 5, 0.7 * u)
        print('After lift', robo.state(1))
        if not active():
            return
        if not robo.state(1).holding:
            print('Lift did not establish a grasp; stopping rather than transporting an empty tool.')
            return
    if not robo.state(0).holding:
        s1 = robo.state(1)
        target = np.array(s1.tip_pos)
        target[1] = -0.025
        target[2] = carry_z
        move(target, -1, 1, 8, 0.7 * u)
        if not active():
            return
        if not robo.state(1).holding:
            print('Source grip lost during carry.', robo.state(1))
            return
        s0 = robo.state(0)
        handoff = np.array(s0.grasp_point)
        ceiling = 0.745 * s0.world_scale
        hover = handoff.copy()
        hover[2] = min(ceiling, handoff[2] + 0.043 * s0.world_scale)
        move(hover, 1, 0, 3, u, target_yaw=nearest_yaw(s0))
        if not active():
            return
        handoff = np.array(robo.state(0).grasp_point)
        r = move(handoff, 1, 0, 4, 0.4 * u)
        if not active():
            return
        if np.linalg.norm(np.array(robo.state(0).tip_pos) - np.array(robo.state(0).grasp_point)) > 0.007:
            print('Receiver did not reach its grasp link; retain source grip.')
            return
        jaw(True, 0, 3)
        jaw(False, 1, 1)
        s1 = robo.state(1)
        retreat = np.array(s1.tip_pos)
        retreat[2] = ceiling
        move(retreat, 1, 1, 2, u)
        print('After handoff', robo.state(0))
        if not active():
            return
        if not robo.state(0).holding:
            jaw(True, 0, 1)
            if not robo.state(0).holding:
                print('Receiver attachment not established.')
                return
    s0 = robo.state(0)
    destination = np.array(s0.place_point if s0.place_point is not None else s0.desired_goal)
    destination[2] = s0.tip_pos[2]
    move(destination, -1, 0, max(1, s0.steps_left - 5), 0.7 * u)
    if active():
        jaw(False, 0, min(6, robo.state().steps_left))
    if active():
        jaw(False, 0, min(6, robo.state().steps_left))
if active():
    complete_transfer()
print('Final authoritative state:', robo.state(0))
print('Status:', 'success' if robo.state(0).success else 'not successful')