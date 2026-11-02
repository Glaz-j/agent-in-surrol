def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    print("start tip", s.tip_pos, "goal", s.desired_goal, "steps_left", s.steps_left)

    # Reaching task: no grasp point. Just drive the tip to the desired goal.
    if s.grasp_point is None:
        g = s.desired_goal
    else:
        g = s.desired_goal  # task is reach; goal is where the tip must go

    gx, gy, gz = g
    hover_z = gz + 2.5 * u

    # Hover above the goal
    r = robo.move_to([gx, gy, hover_z], gripper=1.0, step_clip=0.8 * u,
                     max_steps=30)
    print("hover reached", r.reached, "dist", r.final_dist, "steps", r.steps_used)
    if r.terminated:
        return

    # Descend onto the goal
    r = robo.move_to([gx, gy, gz], gripper=1.0, step_clip=0.3 * u,
                     max_steps=20)
    print("descend reached", r.reached, "dist", r.final_dist, "steps", r.steps_used)
    if r.terminated:
        return

    s2 = robo.state()
    print("final tip", s2.tip_pos, "goal_dist", s2.goal_dist, "success", s2.success)
