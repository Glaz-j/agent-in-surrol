gr = robo.set_gripper(True, steps=4)
print("grip:", gr.jaw_opening_start, "->", gr.jaw_opening_final, "blocked", gr.jaws_blocked, "constraint", gr.grasp_constraint, "left", robo.state().steps_left)
s = robo.state()
g = s.grasp_point
high = g[2] + 3.5*u
m = robo.move_to([g[0], g[1], high], -1.0, step_clip=0.5*u)
st = robo.state()
print("lift", m.reached, m.final_dist, m.steps_used, "holding", st.holding, "tip", st.tip_pos, "left", st.steps_left)