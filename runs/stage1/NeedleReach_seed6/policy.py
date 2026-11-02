def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    print("task:", robo.task, "step:", s.step, "left:", s.steps_left)
    print("tip:", s.tip_pos, "desired:", s.desired_goal, "dist:", s.goal_dist)

    d = s.desired_goal

    # Hover above the goal first for a clean vertical descent.
    hover_z = d[2] + 2.5 * u
    m = robo.move_to([d[0], d[1], hover_z], gripper=1.0,
                     step_clip=0.8 * u)
    print("hover reached:", m.reached, "final:", m.final_xyz,
          "steps_used:", m.steps_used)

    if robo.done:
        return

    # Descend onto the goal point.
    m = robo.move_to([d[0], d[1], d[2]], gripper=1.0,
                     step_clip=0.4 * u)
    print("descent reached:", m.reached, "final:", m.final_xyz,
          "dist:", m.final_dist, "steps_used:", m.steps_used)

    st = robo.state()
    print("final dist to goal:", st.goal_dist, "success:", st.success,
          "terminated:", st.terminated)

    # If not yet within the predicate, fine-tune to the exact goal.
    if not robo.done and st.goal_dist > 0.1 * u:
        m = robo.move_to([d[0], d[1], d[2]], gripper=1.0,
                         step_clip=0.3 * u, max_steps=10)
        st = robo.state()
        print("fine reached:", m.reached, "goal_dist:", st.goal_dist,
              "success:", st.success)
