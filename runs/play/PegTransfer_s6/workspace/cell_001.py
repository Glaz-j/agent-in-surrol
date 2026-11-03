s0 = robo.state()
u = 0.01 * s0.world_scale
print("step", s0.step, "left", s0.steps_left, "u", round(u,4))
print("tip", s0.tip_pos, "yaw", round(s0.tip_euler[2],4))
print("object", s0.object_pos, "obj_yaw", round(s0.object_yaw,4))
print("grasp", s0.grasp_point, "place", s0.place_point, "desired", s0.desired_goal)
print("holding", s0.holding, "jaw", s0.jaw_opening)

g = s0.grasp_point
yaw = s0.object_yaw
high = g[2] + 3.5*u
hover = [g[0], g[1], g[2] + 2.5*u]
print("hover target", [round(v,4) for v in hover], "high", round(high,4))

r1 = robo.move_to(hover, 1.0, target_yaw=yaw, step_clip=1.0*u, max_steps=20)
print("HOVER reached=%s dist=%.4f steps=%d ang=%.3f ang_err=%.3f ang_ok=%s term=%s" % (r1.reached, r1.final_dist, r1.steps_used, r1.final_angle, r1.angle_error, r1.angle_reached, r1.terminated))

r2 = robo.move_to([g[0], g[1], g[2]], 1.0, target_yaw=yaw, step_clip=0.3*u, max_steps=15)
print("DESCEND reached=%s dist=%.4f steps=%d ang_err=%.3f term=%s" % (r2.reached, r2.final_dist, r2.steps_used, r2.angle_error, r2.terminated))

gr = robo.set_gripper(True, steps=4)
print("CLOSE jaw %.3f -> %.3f blocked=%s constraint=%s" % (gr.jaw_opening_start, gr.jaw_opening_final, gr.jaws_blocked, gr.grasp_constraint))

r3 = robo.move_to([g[0], g[1], high], -1.0, step_clip=0.7*u, max_steps=15)
s1 = robo.state()
print("LIFT reached=%s dist=%.4f steps=%d" % (r3.reached, r3.final_dist, r3.steps_used))
print("AFTER LIFT holding=%s left=%d tip=%s obj=%s" % (s1.holding, s1.steps_left, tuple(round(v,4) for v in s1.tip_pos), tuple(round(v,4) for v in s1.object_pos)))
"phaseA done"