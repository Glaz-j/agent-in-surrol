u = 0.01 * robo.world_scale
s0 = robo.state(0); s1 = robo.state(1)
A0g = np.array(s0.grasp_point, dtype=float)
A1g = np.array(s1.grasp_point, dtype=float)
hover1 = A1g + np.array([0.0, 0.0, 0.5*u])   # 5 mm above the grasp point
print("A0g", np.round(A0g,4), "A1g", np.round(A1g,4), "hover1", np.round(hover1,4), "u", u)

r = robo.move_to_both(list(A0g), -1.0, list(hover1), +1.0, step_clip=0.8*u, max_steps=16)
print("drag  A0: reached", r.first.reached, "dist", round(r.first.final_dist,4), "steps", r.first.steps_used, "final", np.round(r.first.final_xyz,4))
print("appr  A1: reached", r.second.reached, "dist", round(r.second.final_dist,4), "steps", r.second.steps_used, "final", np.round(r.second.final_xyz,4))

s0n = robo.state(0); s1n = robo.state(1); sn = robo.state()
print("A0 tip", np.round(s0n.tip_pos,4), "holding0", s0n.holding, "jaw0", round(s0n.jaw_opening,3))
print("A1 tip", np.round(s1n.tip_pos,4), "holding1", s1n.holding, "jaw1", round(s1n.jaw_opening,3))
print("A1 grasp now", None if s1n.grasp_point is None else np.round(s1n.grasp_point,4))
print("ag now", np.round(sn.achieved_goal,4), "gd", round(sn.goal_dist,4), "left", sn.steps_left, "term", sn.terminated)