def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    print("start tip=%s desired=%s dist=%.4f steps_left=%d" %
          (s.tip_pos, s.desired_goal, s.goal_dist, s.steps_left))

    g = s.grasp_point
    if g is None:
        g = s.desired_goal

    dx, dy, dz = s.desired_goal

    # Hover above the goal, then descend onto it.
    try:
        r1 = robo.move_to([dx, dy, dz + 2.5 * u], gripper=1.0,
                          step_clip=0.8 * u, max_steps=20)
        print("hover reached=%s final=%s steps_used=%d" %
              (r1.reached, r1.final_xyz, r1.steps_used))
    except Exception as e:
        print("hover error: %r" % (e,))

    st = robo.state()
    if st.terminated or st.truncated:
        return

    try:
        r2 = robo.move_to([dx, dy, dz], gripper=1.0,
                          step_clip=0.3 * u, max_steps=25)
        print("descend reached=%s final=%s dist=%.5f steps_used=%d" %
              (r2.reached, r2.final_xyz, r2.final_dist, r2.steps_used))
    except Exception as e:
        print("descend error: %r" % (e,))

    st = robo.state()
    print("end tip=%s goal_dist=%.5f success=%s terminated=%s" %
          (st.tip_pos, st.goal_dist, st.success, st.terminated))
