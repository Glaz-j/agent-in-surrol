s = robo.state()
u = 0.01 * s.world_scale
g = s.grasp_point
oy = s.object_yaw
hover_z = g[2] + 2.5*u
high_z  = g[2] + 3.5*u

# Phase A: travel to hover point while turning yaw to the needle's yaw
m1 = robo.move_to([g[0], g[1], hover_z], 1.0, target_yaw=oy, step_clip=1.0*u, max_steps=11)
print("A hover:", "reached", m1.reached, "dist", round(m1.final_dist,4), "steps", m1.steps_used,
      "yaw_err", round(m1.angle_error,3), "yaw_reached", m1.angle_reached, "term", m1.terminated)
print("   tip:", [round(v,4) for v in m1.final_xyz], "yaw now:", round(m1.final_angle,3))

if not m1.terminated:
    # Phase B: slow vertical descent onto the exact grasp point
    m2 = robo.move_to([g[0], g[1], g[2]], 1.0, target_yaw=oy, step_clip=0.4*u, max_steps=9)
    print("B descend:", "reached", m2.reached, "dist", round(m2.final_dist,4), "steps", m2.steps_used,
          "term", m2.terminated)
    print("   tip:", [round(v,4) for v in m2.final_xyz])

    # Phase C: close jaws
    gr = robo.set_gripper(True, arm=0, steps=4)
    print("C close: jaw", round(gr.jaw_opening_start,3), "->", round(gr.jaw_opening_final,3),
          "blocked", gr.jaws_blocked, "constraint", gr.grasp_constraint, "term", gr.terminated)

    # Phase D: lift straight up (gripper held closed)
    m3 = robo.move_to([g[0], g[1], high_z], -1.0, step_clip=0.7*u, max_steps=7)
    st = robo.state()
    print("D lift:", "reached", m3.reached, "dist", round(m3.final_dist,4), "steps", m3.steps_used,
          "term", m3.terminated)
    print("   tip:", [round(v,4) for v in st.tip_pos], "| HOLDING:", st.holding,
          "| achieved:", [round(v,4) for v in st.achieved_goal], "| goal_dist:", round(st.goal_dist,4),
          "| step:", st.step, "left:", st.steps_left)