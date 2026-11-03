g = robo.state().grasp_point
m = robo.move_to([g[0], g[1], g[2]], 1.0, step_clip=0.015, max_steps=15)
print("descend:", m)
gr = robo.set_gripper(True, steps=4)
print("close:", gr)
s = robo.state()
print("after close tip", s.tip_pos, "jaw", s.jaw_opening, "holding", s.holding, "left", s.steps_left, "obj", s.object_pos, "goal_dist", s.goal_dist, "terminated", s.terminated)