u = 0.01*robo.world_scale
s1 = robo.state(1); sn = robo.state()
tip = np.array(s1.tip_pos, dtype=float); ag = np.array(sn.achieved_goal, dtype=float)
dg = np.array(sn.desired_goal, dtype=float)
off = tip - ag
tgt = dg + off
tgt[1] = max(tgt[1], -0.249)   # stay inside psm2's reachable y
print("carry target tip", np.round(tgt,4), "offset", np.round(off,4), "move_dist", round(float(np.linalg.norm(tgt-tip)),4), "left", sn.steps_left)
r = robo.move_to(list(tgt), -1.0, arm=1, step_clip=0.6*u, max_steps=10)
sn = robo.state(); s1 = robo.state(1)
print("CARRY: reached", r.reached, "steps", r.steps_used, "final", np.round(r.final_xyz,4), "residual", round(r.final_dist,4))
print("  ag", np.round(sn.achieved_goal,4), "dg", np.round(dg,4), "goal_dist", round(sn.goal_dist,4))
print("  holding1", s1.holding, "success", sn.success, "term", sn.terminated, "left", sn.steps_left)