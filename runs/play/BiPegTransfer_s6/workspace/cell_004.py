u = 0.01 * robo.state(0).world_scale
s0 = robo.state(0)
place = list(s0.place_point)
zcarry = s0.tip_pos[2]

# Phase 7: psm1 carries the bar to the goal at carry height, psm2 clears upward/away
r = robo.move_to_both([place[0], place[1], zcarry], -1.0,
                      [2.55, -0.15, 3.72], 1.0,
                      step_clip=0.7 * u, max_steps=8)
print("P7 carry a0", r.first.reached, round(r.first.final_dist, 4), r.first.steps_used,
      "| a1", r.second.reached, round(r.second.final_dist, 4), r.second.steps_used)

s0 = robo.state(0)
d = np.array(s0.desired_goal) - np.array(s0.achieved_goal)
print("residual to goal", np.round(d, 4), "goal_dist", round(s0.goal_dist, 4), "steps_left", s0.steps_left)

# Correct the tracked link's xy using feedback (rigid grip: tip delta == object delta)
if abs(d[0]) > 1e-3 or abs(d[1]) > 1e-3:
    tgt = [s0.tip_pos[0] + d[0], s0.tip_pos[1] + d[1], s0.tip_pos[2]]
    r = robo.move_to(tgt, -1.0, step_clip=0.5 * u, max_steps=4)
    print("P7 correct", r.reached, round(r.final_dist, 4), r.steps_used)

s0 = robo.state(0)
print("pre-release achieved", np.round(s0.achieved_goal, 4), "goal_dist", round(s0.goal_dist, 4),
      "holding", s0.holding, "steps_left", s0.steps_left)
try:
    gm = robo.set_gripper(False, arm=0, steps=6)
    print("released steps", gm.steps_used)
except BaseException as e:
    print("exc during release:", type(e).__name__, e)
s0 = robo.state(0)
print("FINAL done", robo.done, "success", s0.success, "goal_dist", round(s0.goal_dist, 4),
      "achieved", np.round(s0.achieved_goal, 4), "desired", np.round(s0.desired_goal, 4),
      "steps_left", s0.steps_left)