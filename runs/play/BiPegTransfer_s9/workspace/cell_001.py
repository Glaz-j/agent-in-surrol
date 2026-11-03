s0 = robo.state(0); s1 = robo.state(1)
print("task:", robo.task, "| n_arms:", robo.n_arms, "| world_scale:", robo.world_scale, "| done:", robo.done)
for s in (s0, s1):
    r = lambda t: None if t is None else [round(v,4) for v in t]
    print("--- arm", s.arm, "| step", s.step, "| steps_left", s.steps_left)
    print("  tip", r(s.tip_pos), "euler", [round(v,4) for v in s.tip_euler], "jaw", round(s.jaw_opening,3))
    print("  object_pos", r(s.object_pos), "object_yaw", None if s.object_yaw is None else round(s.object_yaw,4))
    print("  grasp_point", r(s.grasp_point), "place_point", r(s.place_point))
    print("  achieved", r(s.achieved_goal), "desired", r(s.desired_goal), "goal_dist", round(s.goal_dist,4))
    print("  holding", s.holding, "success", s.success, "terminated", s.terminated, "truncated", s.truncated)
u = 0.01 * s0.world_scale
print("u =", u)