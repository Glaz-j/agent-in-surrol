def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    tip = s.tip_pos
    goal = s.desired_goal
    print("NeedleReach: tip=%s goal=%s steps_left=%d" % (tip, goal, s.steps_left))

    # Compute a hover point above the goal.
    hover = [goal[0], goal[1], goal[2] + 2.5 * u]

    # Move to hover above the goal (fast free-space travel).
    m = robo.move_to(hover, gripper=1.0, step_clip=0.8 * u)
    print("hover: reached=%s dist=%.4f steps=%d" % (m.reached, m.final_dist, m.steps_used))

    # Descend onto the goal with a slow fine approach.
    m = robo.move_to([goal[0], goal[1], goal[2]], gripper=1.0, step_clip=0.3 * u)
    print("descend: reached=%s dist=%.4f steps=%d" % (m.reached, m.final_dist, m.steps_used))

    # If we did not reach, do one more precise attempt.
    s2 = robo.state()
    if not s2.success and not s2.terminated:
        d = s2.desired_goal
        print("retry: dist=%.4f" % s2.goal_dist)
        robo.move_to([d[0], d[1], d[2]], gripper=1.0, step_clip=0.3 * u)

    print("done: success=%s goal_dist=%.4f" % (robo.state().success, robo.state().goal_dist))
