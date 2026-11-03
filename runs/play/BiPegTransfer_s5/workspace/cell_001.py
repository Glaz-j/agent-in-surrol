s0 = robo.state(0)
s1 = robo.state(1)
for nm, s in (("arm0", s0), ("arm1", s1)):
    print(nm, "step", s.step, "left", s.steps_left)
    print("  tip", s.tip_pos, "euler", s.tip_euler)
    print("  object", s.object_pos, "obj_yaw", s.object_yaw)
    print("  grasp", s.grasp_point, "achieved", s.achieved_goal, "desired", s.desired_goal)
    print("  place", s.place_point, "goal_dist", s.goal_dist)
    print("  jaw", s.jaw_opening, "holding", s.holding, "n_arms", s.n_arms)
u = 0.01 * s0.world_scale
print("u =", u, "world_scale", s0.world_scale)