u = 0.01 * s0.world_scale
g = list(s0.grasp_point)
hover = [g[0], g[1], g[2] + 2.5*u]
print('u', u, 'grasp', g, 'hover', hover)
m1 = robo.move_to(hover, 1.0, target_yaw=s0.object_yaw, step_clip=1.0*u, max_steps=14)
print('hover move: reached', m1.reached, 'dist', round(m1.final_dist,4), 'steps', m1.steps_used,
      'final', tuple(round(v,4) for v in m1.final_xyz),
      'angle_reached', m1.angle_reached, 'yaw_err', round(m1.angle_error,3), 'final_yaw', round(m1.final_angle,3))
sA = robo.state()
print('step now', sA.step, 'left', sA.steps_left, 'tip', tuple(round(v,4) for v in sA.tip_pos), 'yaw', round(sA.tip_euler[2],3), 'jaw', round(sA.jaw_opening,3))