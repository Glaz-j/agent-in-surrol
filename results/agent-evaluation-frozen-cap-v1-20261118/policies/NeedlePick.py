def policy():
    s = robo.state()
    u = 0.01 * s.world_scale

    def active():
        q = robo.state()
        return not (q.terminated or q.truncated or q.steps_left <= 0)

    def move(point, grip, speed, limit, yaw=None):
        if not active():
            return None
        kwargs = {}
        if yaw is not None:
            kwargs["target_yaw"] = yaw
        return robo.move_to(
            list(point), gripper=grip, step_clip=speed,
            max_steps=min(limit, robo.state().steps_left), **kwargs
        )

    for attempt in range(2):
        if not active():
            return
        q = robo.state()
        g = np.array(q.grasp_point, dtype=float)
        yaw = q.object_yaw
        # Choose the equivalent jaw alignment requiring the least rotation.
        if yaw is not None:
            current = q.tip_euler[2]
            yaw = current + (yaw - current + math.pi / 2) % math.pi - math.pi / 2

        hover = g + np.array([0.0, 0.0, 2.5 * u])
        result = move(hover, 1.0, 0.8 * u, 13, yaw)
        if not active():
            return
        if result is None or not result.reached:
            print("Hover not reached; stopping safely.")
            return

        # Refresh the grasp point in case the needle settled during approach.
        g = np.array(robo.state().grasp_point, dtype=float)
        result = move(g, 1.0, 0.3 * u, 11, yaw)
        if not active():
            return
        if result is None or not result.reached:
            print("Grasp approach did not converge.")
            return

        robo.set_gripper(True, steps=min(4, robo.state().steps_left))
        if not active():
            return

        high = g[2] + 3.5 * u
        move([g[0], g[1], high], -1.0, 0.4 * u, 11)
        if not active():
            return

        q = robo.state()
        print("Lift:", "holding" if q.holding else "missed",
              "steps left:", q.steps_left)
        if q.holding:
            break
        if attempt == 1 or q.steps_left < 24:
            return
    else:
        return

    q = robo.state()
    destination = np.array(
        q.place_point if q.place_point is not None else q.desired_goal,
        dtype=float
    )
    result = move(
        [destination[0], destination[1], high],
        -1.0, 0.8 * u, 10
    )
    if not active():
        return
    if not robo.state().holding:
        print("Needle lost during transport.")
        return

    move(destination, -1.0, 0.4 * u, 8)
    if not active():
        return

    # Correct any residual displacement of the tracked needle point.
    for _ in range(2):
        q = robo.state()
        if not active() or not q.holding:
            return
        error = np.array(q.desired_goal) - np.array(q.achieved_goal)
        target = np.array(q.tip_pos) + error
        move(target, -1.0, 0.4 * u, 4)

    if active():
        print("Final goal distance:", robo.state().goal_dist)

policy()