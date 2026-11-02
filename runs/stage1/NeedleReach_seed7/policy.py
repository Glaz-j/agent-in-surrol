def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    print("start tip=%s goal=%s dist=%.4f steps_left=%d" % (
        s.tip_pos, s.desired_goal, s.goal_dist, s.steps_left))

    dx, dy, dz = s.desired_goal
    tx, ty, tz = s.tip_pos

    # Pure reaching task: hover above the goal, then descend onto it.
    hover = [dx, dy, dz + 2.5 * u]
    m = robo.move_to(hover, gripper=1.0, step_clip=0.8 * u, tol=0.1 * u)
    print("hover reached=%s dist=%.4f steps_used=%d" % (m.reached, m.final_dist, m.steps_used))
    if m.terminated or m.truncated:
        return

    m = robo.move_to([dx, dy, dz], gripper=1.0, step_clip=0.3 * u, tol=0.05 * u)
    print("descend reached=%s dist=%.4f steps_used=%d goal_dist=%.4f" % (
        m.reached, m.final_dist, m.steps_used, robo.state().goal_dist))
    if m.terminated or m.truncated:
        return

    # If not yet terminated, try a small nudge directly at the goal.
    s = robo.state()
    if s.goal_dist > 0 and not s.terminated:
        dgx, dgy, dgz = s.desired_goal
        m = robo.move_to([dgx, dgy, dgz], gripper=1.0, step_clip=0.2 * u, tol=0.03 * u)
        print("final nudge reached=%s goal_dist=%.4f" % (m.reached, robo.state().goal_dist))
