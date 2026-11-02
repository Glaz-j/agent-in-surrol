def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    print("state: tip=%s goal=%s dist=%.4f steps_left=%d" % (
        s.tip_pos, s.desired_goal, s.goal_dist, s.steps_left))

    goal = list(s.desired_goal)

    # Pure reaching task: hover above the goal, then descend onto it.
    # Free-space travel is fast; final descent is slow and precise.
    hover = [goal[0], goal[1], goal[2] + 2.5 * u]
    print("moving to hover %s" % (hover,))
    m = robo.move_to(hover, gripper=1.0, step_clip=0.8 * u)
    print("hover reached=%s dist=%.4f steps=%d" % (m.reached, m.final_dist, m.steps_used))
    if robo.done:
        return

    print("descending to goal %s" % (goal,))
    m = robo.move_to(goal, gripper=1.0, step_clip=0.3 * u)
    print("descent reached=%s dist=%.4f steps=%d" % (m.reached, m.final_dist, m.steps_used))
    if robo.done:
        return

    # If not yet succeeded, try a slightly finer correction pass.
    s = robo.state()
    if not s.success and s.steps_left > 2:
        g = list(s.desired_goal)
        print("refining to %s" % (g,))
        robo.move_to(g, gripper=1.0, step_clip=0.2 * u)
    print("final: dist=%.4f success=%s" % (robo.state().goal_dist, robo.state().success))
