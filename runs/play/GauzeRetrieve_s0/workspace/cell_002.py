u = 0.01 * robo.world_scale
s = robo.state()
g = s.grasp_point
yaw = s.object_yaw

r1 = robo.move_to([g[0], g[1], g[2] + 2.0*u], 1.0, target_yaw=yaw, step_clip=0.8*u)
print("hover:", r1.reached, round(r1.final_dist,4), "steps", r1.steps_used,
      "yaw_err", round(r1.angle_error,3), r1.angle_reached, r1.rot_kind)

r2 = robo.move_to([g[0], g[1], g[2]], 1.0, step_clip=0.4*u)
print("descend:", r2.reached, round(r2.final_dist,4), "steps", r2.steps_used,
      "tip", [round(v,4) for v in robo.state().tip_pos])

gr = robo.set_gripper(True, steps=4)
print("close:", round(gr.jaw_opening_start,3), "->", round(gr.jaw_opening_final,3),
      "blocked", gr.jaws_blocked, "constraint", gr.grasp_constraint)

r3 = robo.move_to([g[0], g[1], g[2] + 2.5*u], -1.0, step_clip=0.5*u)
s2 = robo.state()
print("lift:", r3.reached, round(r3.final_dist,4), "steps", r3.steps_used,
      "| holding:", s2.holding, "step:", s2.step, "left:", s2.steps_left,
      "| goal_dist:", round(s2.goal_dist,4))
print("object_pos now:", [round(v,4) for v in s2.object_pos])
print("terminated:", s2.terminated, "truncated:", s2.truncated)