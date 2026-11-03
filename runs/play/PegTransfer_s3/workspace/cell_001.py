s0 = robo.state()
u = 0.01 * s0.world_scale
g = [float(v) for v in s0.grasp_point]
yaw = float(s0.object_yaw)
print("task", robo.task, "n_arms", robo.n_arms, "u", u)
print("s0 tip", s0.tip_pos, "euler", [round(v,4) for v in s0.tip_euler], "jaw", s0.jaw_opening)
print("grasp", [round(v,4) for v in g], "obj", s0.object_pos, "obj_yaw", yaw)
print("place", s0.place_point, "desired", s0.desired_goal, "steps_left", s0.steps_left)

hover = [g[0], g[1], g[2] + 2.0*u]
m1 = robo.move_to(hover, 1.0, target_yaw=yaw, step_clip=1.0*u, tol=0.005, max_steps=16)
print("HOVER", "reached", m1.reached, "dist", round(m1.final_dist,4), "steps", m1.steps_used,
      "yawerr", round(m1.angle_error,3), "yawok", m1.angle_reached,
      "final", [round(v,4) for v in m1.final_xyz], "st", robo.state().step)

ok_yaw = m1.angle_reached and abs(m1.angle_error) < 0.15
if m1.reached and ok_yaw:
    d = robo.move_to([g[0], g[1], g[2]], 1.0, target_yaw=yaw, step_clip=0.4*u, max_steps=12)
    print("DESC", "reached", d.reached, "dist", round(d.final_dist,4), "steps", d.steps_used,
          "yawerr", round(d.angle_error,3), "yawok", d.angle_reached,
          "final", [round(v,4) for v in d.final_xyz])
    gr = robo.set_gripper(True, steps=4)
    print("CLOSE jaw", round(gr.jaw_opening_start,3), "->", round(gr.jaw_opening_final,3),
          "blocked", gr.jaws_blocked, "constraint", gr.grasp_constraint, "st", robo.state().step)
    lf = robo.move_to([g[0], g[1], g[2] + 3.5*u], -1.0, step_clip=0.7*u, max_steps=10)
    print("LIFT", "reached", lf.reached, "dist", round(lf.final_dist,4), "steps", lf.steps_used,
          "final", [round(v,4) for v in lf.final_xyz])
    s1 = robo.state()
    print("AFTER LIFT holding", s1.holding, "jaw", round(s1.jaw_opening,3), "obj", s1.object_pos,
          "goal_dist", round(s1.goal_dist,4), "steps_left", s1.steps_left)
else:
    print("ABORT grasp: hover/yaw problem")