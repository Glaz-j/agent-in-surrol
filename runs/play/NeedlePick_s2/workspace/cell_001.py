s0 = robo.state()
u = 0.01 * s0.world_scale
g = list(s0.grasp_point)
yaw = s0.object_yaw
print("INIT tip", s0.tip_pos, "euler", s0.tip_euler)
print("grasp", g, "object_yaw", yaw, "desired", s0.desired_goal, "place", s0.place_point)
print("steps_left", s0.steps_left, "world_scale", s0.world_scale, "jaw", s0.jaw_opening)
hover = [g[0], g[1], g[2] + 2.5*u]
print("hover target", hover)
m = robo.move_to(hover, gripper=1.0, target_yaw=yaw, step_clip=0.8*u, max_steps=12)
print("MOVE1 reached", m.reached, "dist", round(m.final_dist,5), "steps", m.steps_used,
      "angle_reached", m.angle_reached, "angle_err", round(m.angle_error,4), "final_angle", round(m.final_angle,4))
s1 = robo.state()
print("AFTER tip", tuple(round(v,4) for v in s1.tip_pos), "euler", tuple(round(v,4) for v in s1.tip_euler), "steps_left", s1.steps_left)