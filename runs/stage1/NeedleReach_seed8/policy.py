def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    print(f"start tip={s.tip_pos} desired={s.desired_goal} steps_left={s.steps_left}")

    goal = s.desired_goal

    # Pure reach task: no object. Hover above the goal, then descend onto it.
    try:
        hover = [goal[0], goal[1], goal[2] + 3.0 * u]
        m = robo.move_to(hover, gripper=1.0, step_clip=0.8 * u, max_steps=20)
        print(f"hover reached={m.reached} dist={m.final_dist:.4f} steps_used={m.steps_used}")

        m = robo.move_to(list(goal), gripper=1.0, step_clip=0.4 * u, max_steps=20)
        print(f"descend reached={m.reached} dist={m.final_dist:.4f} steps_used={m.steps_used}")

        # If not within tolerance yet, try once more with tighter settings.
        s2 = robo.state()
        print(f"after descend goal_dist={s2.goal_dist:.4f} terminated={s2.terminated}")
        if not s2.terminated and s2.goal_dist > 0.005 and s2.steps_left > 2:
            m = robo.move_to(list(goal), gripper=1.0, step_clip=0.3 * u,
                             tol=0.1 * u, max_steps=max(1, s2.steps_left - 1))
            print(f"final reached={m.reached} dist={m.final_dist:.4f}")
    except BaseException:
        # EpisodeFinished or similar: episode already decided.
        raise
