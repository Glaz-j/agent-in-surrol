u = 0.01 * robo.state(0).world_scale

def near_yaw(target, current):
    best, bd = target, 1e9
    for k in range(-2, 3):
        t = target + k * np.pi
        d = (t - current + np.pi) % (2 * np.pi) - np.pi
        if abs(d) < bd:
            bd, best = abs(d), t
    return best

s0, s1 = robo.state(0), robo.state(1)
g1 = list(s1.grasp_point)
yz0 = near_yaw(s0.object_yaw, s0.tip_euler[2])
yz1 = near_yaw(s1.object_yaw, s1.tip_euler[2])
print("planned yaws", round(yz0, 4), round(yz1, 4), "from", round(s0.tip_euler[2], 4), round(s1.tip_euler[2], 4))

# Phase 1: both arms travel; arm0 to handoff hover above the midline, arm1 above the bar
r = robo.move_to_both([2.585, 0.02, 3.72], 1.0,
                      [g1[0], g1[1], g1[2] + 2.5 * u], 1.0,
                      target_angle0=yz0, target_angle1=yz1,
                      step_clip=1.0 * u, max_steps=12)
print("P1 steps", r.first.steps_used,
      "| a0 reached", r.first.reached, round(r.first.final_dist, 4), "yawerr", round(r.first.angle_error, 3), r.first.angle_reached,
      "| a1 reached", r.second.reached, round(r.second.final_dist, 4), "yawerr", round(r.second.angle_error, 3), r.second.angle_reached)

# Phase 2: arm1 slow vertical descent onto the grasp point
r = robo.move_to([g1[0], g1[1], g1[2]], 1.0, arm=1, target_yaw=yz1, step_clip=0.5 * u, max_steps=8)
print("P2 reached", r.reached, round(r.final_dist, 4), "yawerr", round(r.angle_error, 3), r.angle_reached, "steps", r.steps_used)

# Phase 3: close arm1 then lift
gm = robo.set_gripper(True, arm=1, steps=3)
print("P3 close jaw_final", round(gm.jaw_opening_final, 3), "blocked", gm.jaws_blocked, "constraint", gm.grasp_constraint, "steps", gm.steps_used)
lift = 3.0 * u
r = robo.move_to([g1[0], g1[1], g1[2] + lift], -1.0, arm=1, step_clip=0.7 * u, max_steps=8)
print("P3 lift reached", r.reached, round(r.final_dist, 4), "steps", r.steps_used, "holding", robo.state(1).holding)

if robo.state(1).holding:
    # Phase 4: carry the bar toward the midline
    r = robo.move_to([g1[0], -0.03, g1[2] + lift], -1.0, arm=1, step_clip=0.7 * u, max_steps=8)
    print("P4 carry reached", r.reached, round(r.final_dist, 4), "steps", r.steps_used, "holding", robo.state(1).holding)
else:
    print("GRASP FAILED")

s0, s1 = robo.state(0), robo.state(1)
print("steps_left", s0.steps_left, "steps_used", s0.step)
print("a0 grasp now", np.round(s0.grasp_point, 4), "obj_yaw0", round(s0.object_yaw, 4))
print("a1 tip", np.round(s1.tip_pos, 4), "holding", s1.holding, "obj_pos", np.round(s1.object_pos, 4))
print("achieved", np.round(s0.achieved_goal, 4), "desired", np.round(s0.desired_goal, 4), "place", np.round(s0.place_point, 4))