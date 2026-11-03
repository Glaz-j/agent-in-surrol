s = robo.state()
u = 0.01 * s.world_scale
g = s.grasp_point
print("task", robo.task, "n_arms", robo.n_arms, "world_scale", s.world_scale)
print("step", s.step, "steps_left", s.steps_left)
print("tip", s.tip_pos, "yaw", s.tip_euler[2])
print("grasp", g, "object_yaw", s.object_yaw)
print("place", s.place_point, "desired", s.desired_goal)
print("holding", s.holding, "jaw", s.jaw_opening)

# Phase 1: hover above the gauze while turning the jaws to object_yaw
hover = [g[0], g[1], g[2] + 2.5*u]
m1 = robo.move_to(hover, 1.0, target_yaw=s.object_yaw, step_clip=0.8*u, max_steps=15)
print("hover:", m1.reached, round(m1.final_dist,4), "steps", m1.steps_used, "yaw_reached", m1.angle_reached, "yaw_err", round(m1.angle_error,3))

# Phase 2: slow vertical descent to the exact grasp point
m2 = robo.move_to([g[0], g[1], g[2]], 1.0, target_yaw=s.object_yaw, step_clip=0.3*u, max_steps=12)
print("descend:", m2.reached, round(m2.final_dist,4), "steps", m2.steps_used)

# Phase 3: close
gr = robo.set_gripper(True, steps=4)
print("grip: jaw_final", round(gr.jaw_opening_final,3), "blocked", gr.jaws_blocked, "constraint", gr.grasp_constraint)

# Phase 4: lift straight up, gripper held closed
lift_z = g[2] + 3.5*u
m3 = robo.move_to([g[0], g[1], lift_z], -1.0, max_steps=12)
print("lift:", m3.reached, round(m3.final_dist,4), "steps", m3.steps_used)

s2 = robo.state()
print("AFTER LIFT holding:", s2.holding, "step", s2.step, "steps_left", s2.steps_left, "goal_dist", round(s2.goal_dist,4), "tip", [round(v,4) for v in s2.tip_pos])