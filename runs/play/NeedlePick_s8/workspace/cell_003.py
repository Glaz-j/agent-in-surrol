st = robo.state()
u = 0.01*st.world_scale
tip = np.array(st.tip_pos, dtype=float)
ach = np.array(st.achieved_goal, dtype=float)
des = np.array(st.desired_goal, dtype=float)
off = ach - tip                      # rigid tip->grasp-link offset while held
tgt = des - off                      # tip target that puts the needle's grasp link on the goal
print("off:", np.round(off,4), "| tip target:", np.round(tgt,4), "| step:", st.step, "left:", st.steps_left)

# Phase E: lateral translate at lift height, gripper held closed
m4 = robo.move_to([tgt[0], tgt[1], st.tip_pos[2]], -1.0, step_clip=0.7*u, max_steps=6)
print("E lateral:", "reached", m4.reached, "dist", round(m4.final_dist,4), "steps", m4.steps_used,
      "term", m4.terminated)
st2 = robo.state()
print("   tip:", [round(v,4) for v in st2.tip_pos], "| achieved:", [round(v,4) for v in st2.achieved_goal],
      "| goal_dist:", round(st2.goal_dist,4), "| holding:", st2.holding, "| step:", st2.step)

if not m4.terminated:
    # Phase F: vertical descent onto the goal
    m5 = robo.move_to([tgt[0], tgt[1], tgt[2]], -1.0, step_clip=0.4*u, max_steps=3)
    print("F descend:", "reached", m5.reached, "dist", round(m5.final_dist,4), "steps", m5.steps_used,
          "term", m5.terminated)
    st3 = robo.state()
    print("   tip:", [round(v,4) for v in st3.tip_pos], "| goal_dist:", round(st3.goal_dist,4),
          "| holding:", st3.holding, "| step:", st3.step, "left:", st3.steps_left)
    if not m5.terminated:
        # Phase G: release
        gr2 = robo.set_gripper(False, arm=0, steps=4)
        st4 = robo.state()
        print("G release: jaw ->", round(gr2.jaw_opening_final,3), "term", gr2.terminated,
              "| goal_dist:", round(st4.goal_dist,4), "| holding:", st4.holding,
              "| step:", st4.step, "left:", st4.steps_left)