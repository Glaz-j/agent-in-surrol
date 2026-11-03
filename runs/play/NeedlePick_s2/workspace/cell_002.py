m2 = robo.move_to(g, gripper=1.0, target_yaw=yaw, step_clip=0.3*u, max_steps=16)
print("DESCEND reached", m2.reached, "dist", round(m2.final_dist,5), "steps", m2.steps_used,
      "angle_reached", m2.angle_reached, "angle_err", round(m2.angle_error,4))
gr = robo.set_gripper(True, steps=4)
print("CLOSE jaw", round(gr.jaw_opening_start,4), "->", round(gr.jaw_opening_final,4),
      "blocked", gr.jaws_blocked, "constraint", gr.grasp_constraint, "steps", gr.steps_used)
lift_z = g[2] + 3.5*u
m3 = robo.move_to([g[0], g[1], lift_z], gripper=-1.0, max_steps=16)
print("LIFT reached", m3.reached, "dist", round(m3.final_dist,5), "steps", m3.steps_used)
s2 = robo.state()
print("holding", s2.holding, "achieved", tuple(round(v,4) for v in s2.achieved_goal),
      "goal_dist", round(s2.goal_dist,4), "steps_left", s2.steps_left,
      "terminated", s2.terminated, "jaw", round(s2.jaw_opening,4))