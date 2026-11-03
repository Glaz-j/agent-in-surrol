u = 0.01 * robo.world_scale
A1G = [2.66093, -0.25148, 3.538]
r = robo.move_to([A1G[0], A1G[1], A1G[2]], 1.0, arm=1, step_clip=0.4*u, max_steps=6)
print("descend", r.reached, round(r.final_dist,4), r.steps_used)
g = robo.set_gripper(True, arm=1, steps=3)
print("close", round(g.jaw_opening_start,3), round(g.jaw_opening_final,3), "blocked", g.jaws_blocked,
      "constraint", g.grasp_constraint, "steps", g.steps_used)
r2 = robo.move_to([A1G[0], A1G[1], A1G[2]+2.4*u], -1.0, arm=1, step_clip=0.7*u, max_steps=6)
print("lift", r2.reached, round(r2.final_dist,4), r2.steps_used)
s0 = robo.state(0); s1 = robo.state(1)
print("holding", s1.holding, "| obj", s1.object_pos, "| gp0", s0.grasp_point, "| gp1", s1.grasp_point)
print("tip1", s1.tip_pos, "jaw1", round(s1.jaw_opening,3))
print("step", s0.step, "left", s0.steps_left)