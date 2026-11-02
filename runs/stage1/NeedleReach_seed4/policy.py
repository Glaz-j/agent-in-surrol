def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    print("start tip", s.tip_pos, "goal", s.desired_goal,
          "steps_left", s.steps_left)

    def safe_move(xyz, gripper, **kw):
        try:
            return robo.move_to(xyz, gripper, **kw)
        except Exception as e:
            print("move err", e)
            return None

    try:
        # Hover above the goal, then descend onto it.
        g = s.desired_goal
        hover = [g[0], g[1], g[2] + 2.0 * u]
        m = safe_move(hover, 1.0, step_clip=0.8 * u, max_steps=12)
        print("hover", None if m is None else (m.reached, m.steps_used))

        if not robo.done:
            m = safe_move([g[0], g[1], g[2]], 1.0,
                          step_clip=0.4 * u, max_steps=12, tol=0.1 * u)
            print("descend", None if m is None else (m.reached, m.final_dist,
                                                     m.steps_used))

        # Small extra push directly toward goal if not yet there.
        for _ in range(3):
            if robo.done:
                break
            s2 = robo.state()
            if s2.goal_dist <= 0.1 * u:
                break
            tgt = s2.desired_goal
            safe_move([tgt[0], tgt[1], tgt[2]], 1.0,
                      step_clip=0.4 * u, max_steps=6, tol=0.1 * u)
        print("done", robo.done, "step", robo.state().step)
    except BaseException as e:
        print("stop:", type(e).__name__)
        return
