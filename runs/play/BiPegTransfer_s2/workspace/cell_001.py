s0 = robo.state(0)
s1 = robo.state(1)
print("task:", robo.task, "n_arms:", robo.n_arms, "ws:", robo.world_scale)
for s in (s0, s1):
    print("--- arm", s.arm)
    print(" tip", s.tip_pos, "euler", s.tip_euler, "jaw", s.jaw_opening)
    print(" obj", s.object_pos, "obj_yaw", s.object_yaw)
    print(" grasp", s.grasp_point, "place", s.place_point)
    print(" achieved", s.achieved_goal, "desired", s.desired_goal, "goal_dist", s.goal_dist)
    print(" holding", s.holding, "step", s.step, "left", s.steps_left)
u = 0.01 * robo.world_scale
print("u =", u)