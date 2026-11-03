u = 0.01*robo.world_scale
ip = -0.5235987755982988   # -30 deg
s1 = robo.state(1)
hp = np.array(s1.tip_pos, dtype=float)
# 1) rotate pitch to -30 deg while nudging up 4 mm so the servo iterates
tgt = hp + np.array([0.0, 0.0, 0.004])
r = robo.move_to(list(tgt), +1.0, arm=1, target_pitch=ip, step_clip=0.3*u, max_steps=8)
print("ROT: reached", r.reached, "steps", r.steps_used, "ang_err", round(r.angle_error,4), "ang_reached", r.angle_reached, "final_ang", round(r.final_angle,4))
s1 = robo.state(1)
print("  euler1", np.round(s1.tip_euler,4), "tip1", np.round(s1.tip_pos,4))
print("  grasp1", np.round(s1.grasp_point,4), "ag", np.round(robo.state().achieved_goal,4), "left", robo.state().steps_left)
g1 = np.array(s1.grasp_point, dtype=float)
# 2) descend onto live grasp point
r2 = robo.move_to(list(g1), +1.0, arm=1, step_clip=0.3*u, max_steps=6)
print("DESC: reached", r2.reached, "steps", r2.steps_used, "dist", round(r2.final_dist,4), "final", np.round(r2.final_xyz,4))
s1 = robo.state(1); sn = robo.state()
print("  tip1", np.round(s1.tip_pos,4), "ag", np.round(sn.achieved_goal,4), "left", sn.steps_left)
# 3) close psm2 jaws
gr = robo.set_gripper(True, arm=1, steps=4)
print("CLOSE1: jaw", round(gr.jaw_opening_start,3), "->", round(gr.jaw_opening_final,3), "blocked", gr.jaws_blocked, "constraint", gr.grasp_constraint, "steps", gr.steps_used)
s1 = robo.state(1); sn = robo.state()
print("  holding1", s1.holding, "holding0", robo.state(0).holding, "left", sn.steps_left, "term", sn.terminated)