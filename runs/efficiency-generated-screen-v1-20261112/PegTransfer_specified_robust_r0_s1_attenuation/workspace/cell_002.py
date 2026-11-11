def transfer():
    for attempt in range(2):
        if not running():
            return
        s = robo.state()
        if s.grasp_point is None:
            return
        g = list(s.grasp_point)
        yaw = grasp_yaw(s)
        # Freeze the resting height: a held grasp point moves with the block.
        high = g[2] + 3.5 * u
        hover = [g[0], g[1], g[2] + 1.2 * u]
        print('approach', attempt, s.step)
        if not drive(hover, 1.0, 1.0 * u, 0.04 * u, yaw):
            return
        if not running():
            return
        # Read the current grasp geometry before the precise vertical descent.
        current = robo.state()
        live_g = list(current.grasp_point)
        if math.dist(live_g[:2], g[:2]) > 0.04 * u:
            hover = [live_g[0], live_g[1], max(hover[2], live_g[2] + 1.2 * u)]
            if not drive(hover, 1.0, 0.8 * u, 0.02 * u, yaw):
                return
        g = live_g
        high = g[2] + 3.5 * u
        if not drive(g, 1.0, 0.3 * u, 0.02 * u, yaw):
            return
        if not running():
            return
        print('close and lift', robo.state().step)
        jaw(True, 4)
        if not running():
            return
        lifted = drive([g[0], g[1], high], -1.0, 0.4 * u, 0.04 * u)
        if not running():
            return
        s = robo.state()
        print('lift verified', s.step, s.holding, lifted)
        if not s.holding:
            if attempt == 0 and s.steps_left >= 22:
                jaw(False, 2)
                continue
            return
        if not lifted:
            return
        # Keep the proven transport speed and complete the entire live distance.
        # In particular, do not release merely because nine steps have elapsed.
        p = s.place_point if s.place_point is not None else s.desired_goal
        target = [p[0], p[1], high]
        print('transport', s.step)
        arrived = drive(target, -1.0, 0.8 * u, 0.02 * u)
        if not running():
            return
        s = robo.state()
        if not s.holding:
            if attempt == 0 and s.steps_left >= 22:
                jaw(False, 2)
                continue
            return
        if not arrived:
            return
        # Peg placement requires a drop from clearance height, not a descent.
        print('release over peg', s.step)
        jaw(False, 6)
        if not running():
            return
        s = robo.state()
        if attempt == 0 and s.steps_left >= 22:
            continue
        # Allow any remaining short settling interval, without moving the tip.
        jaw(False, min(4, s.steps_left))
        return

transfer()
final_state = robo.state()
print('native result', final_state.success, 'steps', final_state.step,
      'remaining', final_state.steps_left, 'goal distance', final_state.goal_dist)
