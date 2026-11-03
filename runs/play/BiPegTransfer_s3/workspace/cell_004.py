s0, s1 = robo.state(0), robo.state(1)
print("step", s0.step, "left", s0.steps_left, "done", robo.done)
print("ach", [round(v,4) for v in s0.achieved_goal], "des", [round(v,4) for v in s0.desired_goal], "goal_dist", round(s0.goal_dist,4))
print("G0", [round(v,4) for v in s0.grasp_point], "G1", [round(v,4) for v in s1.grasp_point])
print("tip0", [round(v,4) for v in s0.tip_pos], "tip1", [round(v,4) for v in s1.tip_pos], "holding1", s1.holding)
# feasibility of psm2-only delivery: how far must the block travel?
need_dy = s0.desired_goal[1] - s0.achieved_goal[1]
print("block must travel dy =", round(need_dy,4), "| min steps to re-pick+lift+handoff+deliver ~22 vs steps_left", s0.steps_left)