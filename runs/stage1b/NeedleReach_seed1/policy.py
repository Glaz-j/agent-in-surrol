def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    print("NeedleReach: tip=%s desired=%s dist=%.3f steps_left=%d" % (
        s.tip_pos, s.desired_goal, s.goal_dist, s.steps_left))

    dx, dy, dz = s.desired_goal
    tx, ty, tz = s.tip_pos

    # Hover above the goal first, then descend onto it.
    hover_z = dz + 2.5 * u
    print("Hover above goal")
    robo.move_to([dx, dy, hover_z], gripper=1.0, step_clip=0.8 * u)

    s = robo.state()
    if s.terminated:
        return

    print("Descend to goal")
    robo.move_to([dx, dy, dz], gripper=1.0, step_clip=0.4 * u)

    s = robo.state()
    if s.terminated:
        print("Success: goal_dist=%.4f" % s.goal_dist)
        return

    # One fine adjustment if we did not quite arrive.
    s = robo.state()
    print("Refine: goal_dist=%.4f" % s.goal_dist)
    robo.move_to(list(s.desired_goal), gripper=1.0, step_clip=0.3 * u)
    s = robo.state()
    print("Done: goal_dist=%.4f success=%s" % (s.goal_dist, s.success))
