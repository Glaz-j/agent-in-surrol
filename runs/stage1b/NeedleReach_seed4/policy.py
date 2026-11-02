def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    goal = list(s.desired_goal)
    print("start tip", s.tip_pos, "goal", goal, "steps_left", s.steps_left)

    # Hover above the goal at high speed, then descend onto it precisely.
    hover = [goal[0], goal[1], goal[2] + 2.5 * u]
    m = robo.move_to(hover, gripper=1.0, step_clip=0.8 * u, tol=0.5 * u)
    print("hover reached", m.reached, "dist", m.final_dist, "steps", m.steps_used,
          "terminated", m.terminated)
    if m.terminated or robo.done:
        return

    m = robo.move_to(goal, gripper=1.0, step_clip=0.3 * u)
    print("descend reached", m.reached, "dist", m.final_dist, "steps", m.steps_used,
          "terminated", m.terminated)

    if not robo.done:
        # small corrective pass in case the servo stalled just short
        m2 = robo.move_to(goal, gripper=1.0, step_clip=0.2 * u, max_steps=10)
        print("corrective reached", m2.reached, "dist", m2.final_dist,
              "terminated", m2.terminated)
    print("final state success", robo.state().success, "goal_dist", robo.state().goal_dist)
