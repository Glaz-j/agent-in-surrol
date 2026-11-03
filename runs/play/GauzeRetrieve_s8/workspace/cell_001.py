s = robo.state()
u = 0.01 * s.world_scale
g = tuple(s.grasp_point)
p = tuple(s.place_point)
print("S0", "tip", s.tip_pos, "euler", s.tip_euler, "jaw", s.jaw_opening)
print("S0", "grasp", g, "place", p, "obj", s.object_pos, "obj_yaw", s.object_yaw)
print("S0", "goal_dist", s.goal_dist, "steps_left", s.steps_left, "n_arms", s.n_arms, "u", u)

hover = [g[0], g[1], g[2] + 2.5*u]
m1 = robo.move_to(hover, 1.0, step_clip=1.0*u, tol=0.005, max_steps=15)
print("HOVER reached", m1.reached, "dist", round(m1.final_dist,4), "steps", m1.steps_used, "final", m1.final_xyz)
s1 = robo.state()
print("S1", "tip", s1.tip_pos, "steps_left", s1.steps_left)

m2 = robo.move_to([g[0], g[1], g[2]], 1.0, step_clip=0.4*u, tol=0.0015, max_steps=10)
print("DESC reached", m2.reached, "dist", round(m2.final_dist,4), "steps", m2.steps_used, "final", m2.final_xyz)
s2 = robo.state()
print("S2", "tip", s2.tip_pos, "steps_left", s2.steps_left)

gr = robo.set_gripper(True, steps=4)
print("CLOSE jaw_start", gr.jaw_opening_start, "jaw_final", round(gr.jaw_opening_final,4), "blocked", gr.jaws_blocked, "constraint", gr.grasp_constraint)

high = g[2] + 3.5*u
m3 = robo.move_to([g[0], g[1], high], -1.0, step_clip=0.5*u, tol=0.0015, max_steps=12)
print("LIFT reached", m3.reached, "dist", round(m3.final_dist,4), "steps", m3.steps_used, "final", m3.final_xyz, "term", m3.terminated)
s3 = robo.state()
print("S3 holding", s3.holding, "jaw", round(s3.jaw_opening,4), "obj", s3.object_pos, "ach", s3.achieved_goal, "goal_dist", round(s3.goal_dist,4), "steps_left", s3.steps_left, "success", s3.success)