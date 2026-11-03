s0 = robo.state()
u = 0.01 * s0.world_scale
g = list(s0.grasp_point)
yaw = s0.object_yaw
print("step", s0.step, "left", s0.steps_left, "tip", s0.tip_pos, "yaw0", s0.tip_euler[2])
print("grasp", g, "obj_yaw", yaw, "goal", s0.desired_goal, "place", s0.place_point)
hover = [g[0], g[1], g[2] + 2.5*u]
print("u", u, "hover", hover)
m1 = robo.move_to(hover, gripper=1.0, target_yaw=yaw, step_clip=0.8*u, max_steps=15)
print("hover -> reached", m1.reached, "dist", round(m1.final_dist,4), "steps", m1.steps_used,
      "angle", round(m1.final_angle,4), "err", round(m1.angle_error,4), "ang_reached", m1.angle_reached, "term", m1.terminated)
s1 = robo.state()
print("tip now", tuple(round(v,4) for v in s1.tip_pos), "euler", tuple(round(v,4) for v in s1.tip_euler),
      "jaw", round(s1.jaw_opening,3), "left", s1.steps_left)