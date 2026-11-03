import math
s = robo.state()
u = 0.01 * s.world_scale
print("S0 step=%d left=%d tip=%s yaw=%.4f jaw=%.4f" % (s.step, s.steps_left, s.tip_pos, s.tip_euler[2], s.jaw_opening))
print("grasp=%s obj_yaw=%.4f goal=%s place=%s obj=%s holding=%s" % (
    s.grasp_point, s.object_yaw, s.desired_goal, s.place_point, s.object_pos, s.holding))

g = s.grasp_point
ty = s.object_yaw + math.pi   # same grasp axis, shortest turn (~0.7 rad)
print("target_yaw", ty, "from", s.tip_euler[2])

hover = [g[0], g[1], g[2] + 2.5*u]
m1 = robo.move_to(hover, gripper=1.0, target_yaw=ty, step_clip=0.8*u)
print("hover reached=%s dist=%.4f steps=%d yaw_err=%.4f yaw_ok=%s" % (m1.reached, m1.final_dist, m1.steps_used, m1.angle_error, m1.angle_reached))

m2 = robo.move_to(list(g), gripper=1.0, target_yaw=ty, step_clip=0.3*u)
print("desc  reached=%s dist=%.4f steps=%d yaw_err=%.4f yaw_ok=%s" % (m2.reached, m2.final_dist, m2.steps_used, m2.angle_error, m2.angle_reached))

gr = robo.set_gripper(True, steps=4)
print("close jaw %.3f->%.3f blocked=%s constraint=%s steps=%d" % (gr.jaw_opening_start, gr.jaw_opening_final, gr.jaws_blocked, gr.grasp_constraint, gr.steps_used))

m3 = robo.move_to([g[0], g[1], g[2] + 3.5*u], gripper=-1.0)
s2 = robo.state()
print("lift  reached=%s dist=%.4f steps=%d holding=%s" % (m3.reached, m3.final_dist, m3.steps_used, s2.holding))
print("S1 step=%d left=%d tip=%s goal_dist=%.5f success=%s term=%s" % (s2.step, s2.steps_left, s2.tip_pos, s2.goal_dist, s2.success, s2.terminated))