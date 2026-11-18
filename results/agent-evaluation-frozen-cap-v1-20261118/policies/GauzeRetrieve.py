def retrieve_gauze():
    s = robo.state()
    u = 0.01 * s.world_scale

    def active():
        q = robo.state()
        return not (q.success or q.terminated or q.truncated) and q.steps_left > 0

    def move(target, grip, speed, limit):
        if not active():
            return None
        return robo.move_to(
            list(target),
            gripper=grip,
            step_clip=speed * u,
            max_steps=min(limit, robo.state().steps_left),
        )

    for attempt in range(2):
        if not active():
            return
        s = robo.state()
        g = np.array(s.grasp_point, dtype=float)
        high = g[2] + 3.5 * u
        hover = g.copy()
        hover[2] += 2.5 * u

        print("Approach gauze", attempt + 1)
        result = move(hover, 1.0, 0.8, 13)
        if not active():
            return
        if result is None or not result.reached:
            print("Hover not reached")
            return

        result = move(g, 1.0, 0.3, 12)
        if not active():
            return
        if result is None or not result.reached:
            print("Grasp point not reached")
            return

        robo.set_gripper(True, steps=min(4, robo.state().steps_left))
        if not active():
            return

        print("Lift with jaws closed")
        move([g[0], g[1], high], -1.0, 0.4, 12)
        if not active():
            return

        s = robo.state()
        if s.holding:
            break
        print("No holding constraint after lift")
        if attempt == 1 or s.steps_left < 20:
            return
    else:
        return

    print("Transport gauze toward goal")
    s = robo.state()
    offset = np.array(s.achieved_goal) - np.array(s.tip_pos)
    target = np.array(s.desired_goal) - offset
    result = move([target[0], target[1], high], -1.0, 0.8, 12)
    if not active():
        return
    if not robo.state().holding:
        print("Gauze slipped during transport")
        return

    for _ in range(3):
        if not active():
            return
        s = robo.state()
        if not s.holding:
            return
        correction = np.array(s.desired_goal) - np.array(s.achieved_goal)
        target = np.array(s.tip_pos) + correction
        result = move(target, -1.0, 0.4, 8)
        if not active():
            return
        print("Remaining goal distance:", robo.state().goal_dist)
        if result is None or (not result.reached and result.steps_used == 0):
            return

    print("Final state:", robo.state().success, robo.state().goal_dist)

retrieve_gauze()