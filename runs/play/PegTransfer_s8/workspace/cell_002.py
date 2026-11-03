s = robo.state(); u = 0.01*s.world_scale
g = s.grasp_point; yaw = s.object_yaw
# Phase 2: slow vertical descent to the exact grasp point
r2 = robo.move_to([g[0], g[1], g[2]], 1.0, target_yaw=yaw, step_clip=0.5*u)
print("descend: reached", r2.reached, "dist", round(r2.final_dist,4), "steps", r2.steps_used, "ang_ok", r2.angle_reached)
s = robo.state(); print("  tip", [round(v,4) for v in s.tip_pos], "step", s.step, "left", s.steps_left)
# Phase 3: close jaws
gr = robo.set_gripper(True, steps=4)
print("close: opening", round(gr.jaw_opening_start,3), "->", round(gr.jaw_opening_final,3), "blocked", gr.jaws_blocked, "constraint", gr.grasp_constraint, "steps", gr.steps_used)
# Phase 4: LIFT with gripper held closed
lift = [g[0], g[1], g[2] + 3.5*u]
r3 = robo.move_to(lift, -1.0, step_clip=0.6*u)
s = robo.state()
print("lift: reached", r3.reached, "steps", r3.steps_used, "| holding", s.holding, "| step", s.step, "left", s.steps_left, "jaw", round(s.jaw_opening,3))
print("  tip", [round(v,4) for v in s.tip_pos], "grasp_now", s.grasp_point, "goal_dist", round(s.goal_dist,4), "terminated", s.terminated)