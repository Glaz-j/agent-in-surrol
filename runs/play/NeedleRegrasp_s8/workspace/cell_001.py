import json
s0 = robo.state(0)
s1 = robo.state(1)
print("n_arms", robo.n_arms, "task", robo.task, "world_scale", robo.world_scale)
for s in (s0, s1):
    print("ARM", s.arm, "step", s.step, "left", s.steps_left)
    print("  tip", s.tip_pos, "euler", s.tip_euler, "jaw", s.jaw_opening)
    print("  obj", s.object_pos, "obj_yaw", s.object_yaw, "grasp", s.grasp_point)
    print("  ach", s.achieved_goal, "des", s.desired_goal, "place", s.place_point)
    print("  holding", s.holding, "gdist", s.goal_dist, "succ", s.success)