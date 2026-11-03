s = robo.state()
u = 0.01 * s.world_scale
print("task:", robo.task, "| arms:", robo.n_arms, "| step:", s.step, "left:", s.steps_left, "| world_scale:", s.world_scale, "| u:", u)
print("tip:", [round(v,4) for v in s.tip_pos], "euler:", [round(v,3) for v in s.tip_euler], "jaw:", s.jaw_opening)
print("object:", s.object_pos, "yaw:", s.object_yaw)
print("grasp:", s.grasp_point, "place:", s.place_point, "desired:", s.desired_goal, "goal_dist:", round(s.goal_dist,4))
g = s.grasp_point
yaw = s.object_yaw
hover = [g[0], g[1], g[2] + 2.5*u]
print("HOVER target:", [round(v,4) for v in hover])
r1 = robo.move_to(hover, 1.0, target_yaw=yaw, step_clip=1.0*u)
print("hover result: reached", r1.reached, "dist", round(r1.final_dist,4), "steps", r1.steps_used, "angle_reached", r1.angle_reached, "angle_err", round(r1.angle_error,3))
s = robo.state()
print("after hover: step", s.step, "left", s.steps_left, "tip", [round(v,4) for v in s.tip_pos], "yaw", round(s.tip_euler[2],3), "terminated", s.terminated)