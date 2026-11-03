u = 0.01 * robo.state(0).world_scale
s0, s1 = robo.state(0), robo.state(1)
gp0 = list(s0.grasp_point)
yz0 = near_yaw(s0.object_yaw, s0.tip_euler[2])
print("gp0", np.round(gp0, 4), "yz0", round(yz0, 4), "cur yaw", round(s0.tip_euler[2], 4))

# Phase 5a: psm1 lateral at hover height to above the bar's grasp point
r = robo.move_to([gp0[0], gp0[1], 3.72], 1.0, target_yaw=yz0, step_clip=1.0 * u, max_steps=5)
print("P5a reached", r.reached, round(r.final_dist, 4), "yawerr", round(r.angle_error, 3), r.angle_reached, "steps", r.steps_used)

# Phase 5b: slow vertical descent onto the bar
r = robo.move_to(gp0, 1.0, target_yaw=yz0, step_clip=0.4 * u, max_steps=5)
print("P5b reached", r.reached, round(r.final_dist, 4), "yawerr", round(r.angle_error, 3), r.angle_reached, "steps", r.steps_used)

# Phase 6a: close the NEW jaw first
gm = robo.set_gripper(True, arm=0, steps=3)
print("P6a close a0 jaw_final", round(gm.jaw_opening_final, 3), "blocked", gm.jaws_blocked, "constraint", gm.grasp_constraint, "steps", gm.steps_used)

# Phase 6b: open the OLD jaw second
gm = robo.set_gripper(False, arm=1, steps=3)
print("P6b open a1 jaw_final", round(gm.jaw_opening_final, 3), "steps", gm.steps_used)

s0, s1 = robo.state(0), robo.state(1)
print("holding a0", s0.holding, "a1", s1.holding, "steps_left", s0.steps_left)
print("gp0 now", np.round(s0.grasp_point, 4), "achieved", np.round(s0.achieved_goal, 4), "tip0", np.round(s0.tip_pos, 4))
print("a1 tip", np.round(s1.tip_pos, 4), "jaw", round(s1.jaw_opening, 3))