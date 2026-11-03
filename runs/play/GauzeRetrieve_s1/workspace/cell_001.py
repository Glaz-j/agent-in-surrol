s = robo.state()
u = 0.01 * s.world_scale
g = s.grasp_point
p = s.place_point
print("step", s.step, "left", s.steps_left, "u", u, "scale", s.world_scale)
print("tip", s.tip_pos, "euler", s.tip_euler, "jaw", s.jaw_opening)
print("grasp", g, "place", p, "desired", s.desired_goal, "obj_yaw", s.object_yaw, "obj", s.object_pos, "holding", s.holding)
hover = [g[0], g[1], g[2] + 2.5*u]
print("hover target", hover)
m = robo.move_to(hover, 1.0, target_yaw=s.object_yaw, step_clip=0.05, max_steps=20)
print("hover move:", m)
s = robo.state()
print("after hover tip", s.tip_pos, "yaw", s.tip_euler[2], "jaw", s.jaw_opening, "left", s.steps_left, "terminated", s.terminated)