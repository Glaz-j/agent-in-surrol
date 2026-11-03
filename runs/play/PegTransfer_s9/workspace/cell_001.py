s = robo.state()
print('task:', robo.task, '| n_arms:', robo.n_arms, '| world_scale:', s.world_scale)
print('step:', s.step, 'steps_left:', s.steps_left, '| terminated:', s.terminated, 'truncated:', s.truncated)
print('tip:', tuple(round(v,4) for v in s.tip_pos), 'euler:', tuple(round(v,4) for v in s.tip_euler), 'jaw:', round(s.jaw_opening,4))
print('object:', tuple(round(v,4) for v in s.object_pos), 'object_yaw:', round(s.object_yaw,4))
print('grasp_point:', tuple(round(v,4) for v in s.grasp_point))
print('achieved:', tuple(round(v,4) for v in s.achieved_goal), 'desired:', tuple(round(v,4) for v in s.desired_goal), 'goal_dist:', round(s.goal_dist,5))
print('place:', tuple(round(v,4) for v in s.place_point), 'holding:', s.holding, 'success:', s.success)

u = 0.01 * s.world_scale
g = list(s.grasp_point); yaw = s.object_yaw
h = g[2] + 2.5*u
print('u=%.3f hover_z=%.4f lift_z=%.4f yaw_target=%.4f' % (u, h, g[2]+3.5*u, yaw))

r = robo.move_to([g[0], g[1], h], 1.0, target_yaw=yaw, step_clip=0.9*u, max_steps=12)
s = robo.state()
print('HOVER reached=%s dist=%.4f yaw_ok=%s yaw_err=%.3f used=%d step=%d left=%d'
      % (r.reached, r.final_dist, r.angle_reached, r.angle_error, r.steps_used, s.step, s.steps_left))
print('  tip now:', tuple(round(v,4) for v in s.tip_pos), 'euler:', tuple(round(v,4) for v in s.tip_euler), 'jaw:', round(s.jaw_opening,4))