def run(robo):
    s = robo.state()
    print("start", s.tip_pos, "goal", s.desired_goal, "dist", s.goal_dist,
          "steps_left", s.steps_left)

    if s.terminated:
        return

    u = 0.01 * s.world_scale
    goal = list(s.desired_goal)
    tip = list(s.tip_pos)

    # Hover above the goal, travel fast in free space.
    hover = [goal[0], goal[1], goal[2] + 2.5 * u]
    m = robo.move_to(hover, gripper=1.0, step_clip=0.8 * u)
    print("hover reached", m.reached, "final", m.final_xyz, "dist", m.final_dist,
          "steps_used", m.steps_used)
    if m.terminated or m.truncated:
        return

    # Slow, precise descent onto the goal point.
    m = robo.move_to(goal, gripper=1.0, step_clip=0.3 * u)
    print("descend reached", m.reached, "final", m.final_xyz, "dist", m.final_dist,
          "steps_used", m.steps_used)

    s2 = robo.state()
    print("end success", s2.success, "goal_dist", s2.goal_dist,
          "tip", s2.tip_pos, "steps_left", s2.steps_left)
