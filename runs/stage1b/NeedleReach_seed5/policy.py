def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    print("start tip:", s.tip_pos, "desired:", s.desired_goal,
          "steps_left:", s.steps_left)

    goal = list(s.desired_goal)
    tip = list(s.tip_pos)

    # Approach from above, then descend onto the goal.
    hover = [goal[0], goal[1], goal[2] + 2.5 * u]
    print("hover ->", hover)
    robo.move_to(hover, gripper=1.0, step_clip=0.8 * u, max_steps=40)

    s = robo.state()
    if s.terminated:
        return
    print("descend ->", goal)
    robo.move_to(goal, gripper=1.0, step_clip=0.3 * u, tol=0.02 * 0.01 * s.world_scale,
                 max_steps=40)

    s = robo.state()
    print("final tip:", s.tip_pos, "goal_dist:", s.goal_dist,
          "success:", s.success, "steps_left:", s.steps_left)
