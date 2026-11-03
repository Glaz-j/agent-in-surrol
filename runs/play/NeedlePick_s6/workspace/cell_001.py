s = robo.state()
u = 0.01 * s.world_scale
g = s.grasp_point
p = s.place_point
print("step", s.step, "steps_left", s.steps_left, "u", u)
print("tip", s.tip_pos, "yaw", round(s.tip_euler[2], 4), "pitch", round(s.tip_euler[1], 4))
print("obj_yaw", s.object_yaw, "grasp", g, "place", p, "desired", s.desired_goal)
print("goal_dist", round(s.goal_dist, 4), "holding", s.holding, "jaw", s.jaw_opening)
m1 = robo.move_to([g[0], g[1], g[2] + 2.5 * u], 1.0,
                  target_yaw=s.object_yaw, step_clip=0.8 * u, max_steps=20)
print("hover: reached", m1.reached, "steps", m1.steps_used, "dist", round(m1.final_dist, 4),
      "yaw", round(m1.final_angle, 4), "yaw_ok", m1.angle_reached, "err", round(m1.angle_error, 4))
s = robo.state()
print("after hover: step", s.step, "left", s.steps_left, "tip", tuple(round(v, 4) for v in s.tip_pos),
      "yaw", round(s.tip_euler[2], 4), "jaw", round(s.jaw_opening, 3), "done", robo.done)