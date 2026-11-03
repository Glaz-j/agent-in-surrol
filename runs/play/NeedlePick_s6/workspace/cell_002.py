s = robo.state()
u = 0.01 * s.world_scale
g = s.grasp_point
m2 = robo.move_to([g[0], g[1], g[2]], 1.0, target_yaw=s.object_yaw,
                  step_clip=0.3 * u, max_steps=15)
print("descend: reached", m2.reached, "steps", m2.steps_used, "dist", round(m2.final_dist, 5),
      "yaw", round(m2.final_angle, 4), "yaw_ok", m2.angle_reached)
gr = robo.set_gripper(True, steps=4)
print("close: jaw", round(gr.jaw_opening_start, 3), "->", round(gr.jaw_opening_final, 3),
      "blocked", gr.jaws_blocked, "constraint", gr.grasp_constraint)
s = robo.state()
print("at grasp: tip", tuple(round(v, 4) for v in s.tip_pos), "achieved", tuple(round(v, 4) for v in s.achieved_goal))
m3 = robo.move_to([g[0], g[1], g[2] + 3.5 * u], -1.0, max_steps=15)
print("lift: reached", m3.reached, "steps", m3.steps_used, "dist", round(m3.final_dist, 5))
s = robo.state()
print("after lift: step", s.step, "left", s.steps_left, "holding", s.holding,
      "goal_dist", round(s.goal_dist, 4), "jaw", round(s.jaw_opening, 3),
      "tip", tuple(round(v, 4) for v in s.tip_pos), "achieved", tuple(round(v, 4) for v in s.achieved_goal))
print("done", robo.done)