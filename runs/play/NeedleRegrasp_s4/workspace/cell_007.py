u = 0.01*robo.world_scale
s0 = robo.state(0); s1 = robo.state(1)
E1 = tuple(s0.achieved_goal)          # needle end (link1) on tray
hover1 = (E1[0], E1[1], E1[2] + 0.8*u)   # 0.04 above needle end
retreat0 = (2.8568, 0.150, 3.710)
print("E1", E1, "hover1", hover1, "retreat0", retreat0)
r = robo.move_to_both(list(retreat0), -1.0, list(hover1), +1.0, step_clip=1.0*u, tol=0.002, max_steps=8)
print("a0 reached=%s dist=%.4f steps=%d | a1 reached=%s dist=%.4f steps=%d term=%s" % (r.first.reached, r.first.final_dist, r.first.steps_used, r.second.reached, r.second.final_dist, r.second.steps_used, r.first.terminated))
show("T4")