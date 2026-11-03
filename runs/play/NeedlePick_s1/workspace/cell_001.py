s = robo.state()
u = 0.01 * s.world_scale
g = s.grasp_point
print("state:", s)
print("u=", u, "grasp_point=", g, "object_pos=", s.object_pos, "object_yaw=", s.object_yaw)
print("desired=", s.desired_goal, "place=", s.place_point, "tip=", s.tip_pos, "euler=", s.tip_euler)
hover = [g[0], g[1], g[2] + 2.5 * u]
print("hover target:", hover)
m = robo.move_to(hover, gripper=1.0, target_yaw=s.object_yaw, step_clip=0.8 * u)
print("hover move:", m)
s1 = robo.state()
print("after hover: tip=", s1.tip_pos, "yaw=", s1.tip_euler[2], "steps_left=", s1.steps_left)