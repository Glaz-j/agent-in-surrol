s = robo.state()
u = 0.01 * s.world_scale
print('u=', u, 'step=', s.step, 'steps_left=', s.steps_left)
print('tip=', s.tip_pos, 'euler=', s.tip_euler, 'jaw=', s.jaw_opening)
print('obj=', s.object_pos, 'obj_yaw=', s.object_yaw)
print('grasp=', s.grasp_point, 'achieved=', s.achieved_goal)
print('desired=', s.desired_goal, 'place=', s.place_point, 'dist=', s.goal_dist)

g = list(s.grasp_point); dg = list(s.desired_goal); oy = s.object_yaw

hover = [g[0], g[1], g[2] + 2.5*u]
m1 = robo.move_to(hover, 1.0, target_yaw=oy, step_clip=0.8*u)
print('HOVER reached=%s dist=%.4f steps=%d yaw_reached=%s yaw_err=%.3f' % (m1.reached, m1.final_dist, m1.steps_used, m1.angle_reached, m1.angle_error))

m2 = robo.move_to([g[0], g[1], g[2]], 1.0, target_yaw=oy, step_clip=0.3*u)
print('DESC reached=%s dist=%.4f steps=%d yaw_reached=%s yaw_err=%.3f' % (m2.reached, m2.final_dist, m2.steps_used, m2.angle_reached, m2.angle_error))

gr = robo.set_gripper(True, steps=4)
print('GRIP start=%.3f final=%.3f blocked=%s constraint=%s' % (gr.jaw_opening_start, gr.jaw_opening_final, gr.jaws_blocked, gr.grasp_constraint))

m3 = robo.move_to([g[0], g[1], g[2] + 3.5*u], -1.0)
print('LIFT reached=%s dist=%.4f steps=%d' % (m3.reached, m3.final_dist, m3.steps_used))

s2 = robo.state()
print('POST tip=', s2.tip_pos, 'achieved=', s2.achieved_goal, 'obj=', s2.object_pos, 'holding=', s2.holding, 'goal_dist=%.5f' % s2.goal_dist, 'steps_left=', s2.steps_left, 'jaw=', s2.jaw_opening)