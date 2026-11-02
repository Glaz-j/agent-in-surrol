def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    print("start tip", s.tip_pos, "goal", s.desired_goal,
          "dist", s.goal_dist, "steps_left", s.steps_left)

    # Pure reaching task: no object to grasp, just drive the tip to desired_goal.
    gx, gy, gz = s.desired_goal
    tx, ty, tz = s.tip_pos

    # Hover above the goal first (fast traversal), then slow precision descent.
    hover_z = gz + 2.5 * u
    print("phase 1: hover above goal")
    robo.move_to([gx, gy, hover_z], gripper=1.0,
                 step_clip=0.8 * u, tol=0.002 * u)

    print("phase 2: descend to goal")
    robo.move_to([gx, gy, gz], gripper=1.0,
                 step_clip=0.3 * u)

    s2 = robo.state()
    print("done tip", s2.tip_pos, "goal_dist", s2.goal_dist,
          "success", s2.success)

    # If we are close but not quite inside tolerance, do a short refine.
    if not s2.success and not s2.terminated and s2.steps_left > 2:
        robo.move_to([gx, gy, gz], gripper=1.0, step_clip=0.3 * u)
    return
