def reach_goal():
    s = robo.state()
    u = 0.01 * s.world_scale

    if s.success or s.truncated:
        return

    goal = np.array(s.desired_goal, dtype=float)
    hover = goal.copy()
    hover[2] += 1.5 * u

    result = robo.move_to(
        hover.tolist(),
        gripper=1.0,
        step_clip=u,
        max_steps=min(15, s.steps_left),
    )
    print("Hover:", result.reached)

    for _ in range(3):
        s = robo.state()
        if s.success or s.terminated or s.truncated or s.steps_left <= 0:
            return

        result = robo.move_to(
            list(s.desired_goal),
            gripper=1.0,
            step_clip=0.8 * u,
            max_steps=min(12, s.steps_left),
        )
        print("Reach:", result.reached, "distance:", robo.state().goal_dist)

        if result.terminated or result.truncated:
            return

reach_goal()