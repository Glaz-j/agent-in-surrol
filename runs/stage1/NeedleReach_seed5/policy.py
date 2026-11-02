def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    print("NeedleReach: tip=%s desired=%s dist=%.4f steps_left=%d" %
          (s.tip_pos, s.desired_goal, s.goal_dist, s.steps_left))

    goal = list(s.desired_goal)

    # Hover above the goal, then descend onto it.
    hover = [goal[0], goal[1], goal[2] + 2.5 * u]
    try:
        robo.move_to(hover, gripper=1.0, step_clip=0.8 * u)
        print("hover done, tip=%s" % (robo.state().tip_pos,))
    except BaseException:
        return

    try:
        m = robo.move_to(goal, gripper=1.0, step_clip=0.3 * u, tol=0.1 * u)
        print("descend reached=%s final_dist=%.4f tip=%s" %
              (m.reached, m.final_dist, m.final_xyz))
    except BaseException:
        return

    st = robo.state()
    print("final: goal_dist=%.4f success=%s terminated=%s" %
          (st.goal_dist, st.success, st.terminated))

    # A tiny nudge if not yet within threshold.
    if not st.terminated and st.goal_dist > 0.1 * u:
        try:
            d = st.desired_goal
            robo.move_to(list(d), gripper=1.0, step_clip=0.3 * u, tol=0.05 * u)
            st = robo.state()
            print("nudge: goal_dist=%.4f success=%s" % (st.goal_dist, st.success))
        except BaseException:
            return
