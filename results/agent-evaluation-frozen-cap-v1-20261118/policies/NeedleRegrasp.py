def needle_regrasp_policy():
    def active():
        s = robo.state()
        return not (s.success or s.terminated or s.truncated or s.steps_left <= 0)

    def budget(limit):
        return max(1, min(limit, robo.state().steps_left))

    def vec(x):
        return np.asarray(x, dtype=float)

    s0 = robo.state(arm=0)
    s1 = robo.state(arm=1)
    if not active():
        return

    scale = s0.world_scale
    u = 0.01 * scale
    pitch = -math.pi / 6.0
    grasp_offset = np.array([0.0008 * scale, 0.0, 0.0])

    if not s1.holding:
        if s1.grasp_point is None or not s0.holding:
            print("No available initial needle grasp.")
            return

        p0 = vec(s0.tip_pos)
        g1 = vec(s1.grasp_point)

        # Center the two gripping locations across the handoff line.
        shift = np.array([0.0, -0.5 * (p0[1] + g1[1]), 0.0])
        donor_target = p0 + shift
        receiver_hover = g1 + shift + grasp_offset
        receiver_hover[2] += 0.16 * u

        print("Center needle and approach with receiving arm.")
        result = robo.move_to_both(
            donor_target.tolist(), -1.0,
            receiver_hover.tolist(), 1.0,
            target_angle0=pitch,
            target_angle1=pitch,
            step_clip=0.5 * u,
            max_steps=budget(16),
        )
        if not active():
            return

        # Use the actual needle location after transport and rotation.
        s1 = robo.state(arm=1)
        if s1.grasp_point is None:
            return
        contact = vec(s1.grasp_point) + grasp_offset
        hover = contact.copy()
        hover[2] += 0.16 * u

        if np.linalg.norm(vec(s1.tip_pos) - hover) > 0.04 * u:
            result = robo.move_to(
                hover.tolist(), 1.0, arm=1,
                target_pitch=pitch,
                step_clip=0.5 * u,
                max_steps=budget(5),
            )
            if not active():
                return
            if not result.reached:
                print("Receiving hover unreachable; retaining donor grasp.")
                return

        contact = vec(robo.state(arm=1).grasp_point) + grasp_offset
        result = robo.move_to(
            contact.tolist(), 1.0, arm=1,
            step_clip=0.3 * u,
            max_steps=budget(5),
        )
        if not active():
            return
        if not result.reached:
            print("Receiving grasp point unreachable; retaining donor grasp.")
            return

        print("Close receiving jaws before releasing donor.")
        robo.set_gripper(True, arm=1, steps=budget(4))
        if not active():
            return
        robo.set_gripper(False, arm=0, steps=budget(1))
        if not active():
            return

        # Retreat only along -x: upward or lateral donor motion can
        # sweep the shaft through the needle.
        retreat = vec(robo.state(arm=0).tip_pos)
        retreat[0] -= 2.0 * u
        receiver_pose = vec(robo.state(arm=1).tip_pos)
        robo.move_to_both(
            retreat.tolist(), 1.0,
            receiver_pose.tolist(), -1.0,
            step_clip=0.5 * u,
            max_steps=budget(6),
        )
        if not active():
            return

        if not robo.state(arm=1).holding:
            # A small vertical lift permits a pending contact grasp to latch.
            lift = vec(robo.state(arm=1).tip_pos)
            lift[2] += 0.4 * u
            robo.move_to(
                lift.tolist(), -1.0, arm=1,
                step_clip=0.3 * u,
                max_steps=budget(3),
            )
            if not active():
                return
            if not robo.state(arm=1).holding:
                print("Receiving grasp did not latch.")
                return

    print("Receiving arm holds needle; transport tracked point to goal.")
    for _ in range(3):
        if not active():
            return
        s = robo.state(arm=1)
        if not s.holding:
            return

        # Correct using the tracked point, preserving the current rigid
        # tool-to-needle offset rather than assuming a nominal grasp.
        error = vec(s.desired_goal) - vec(s.achieved_goal)
        target = vec(s.tip_pos) + error
        result = robo.move_to(
            target.tolist(), -1.0, arm=1,
            step_clip=0.5 * u,
            max_steps=budget(16),
        )
        if not active():
            return
        if result.steps_used == 0 or (
            result.reached and robo.state(arm=1).goal_dist < 0.1 * u
        ):
            break

    if active() and robo.state(arm=1).goal_dist < 0.2 * u:
        robo.set_gripper(False, arm=1, steps=budget(4))

    s = robo.state()
    print("Success:", s.success, "goal distance:", s.goal_dist,
          "steps remaining:", s.steps_left)


needle_regrasp_policy()