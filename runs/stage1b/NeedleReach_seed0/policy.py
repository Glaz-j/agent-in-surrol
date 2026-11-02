def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    goal = list(s.desired_goal)
    print("NeedleReach: tip", s.tip_pos, "goal", goal, "steps_left", s.steps_left)

    # Hover above the goal, then descend onto it.
    hover = [goal[0], goal[1], goal[2] + 2.5 * u]
    m1 = robo.move_to(hover, gripper=1.0, step_clip=0.8 * u)
    print("hover reached", m1.reached, "final", m1.final_xyz)

    m2 = robo.move_to(goal, gripper=1.0, step_clip=0.3 * u)
    print("descend reached", m2.reached, "final", m2.final_xyz)

    # Nudge closer if not yet converged.
    s = robo.state()
    if not s.terminated and s.goal_dist > 0.02 * u:
        robo.move_to(list(s.desired_goal), gripper=1.0, step_clip=0.3 * u)

    s = robo.state()
    print("done: goal_dist", s.goal_dist, "terminated", s.terminated)
