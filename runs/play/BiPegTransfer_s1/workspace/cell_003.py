u = 0.01 * robo.world_scale
s = robo.state(0)
g = s.grasp_point
hover = [g[0], g[1], g[2] + 2.0*u]
print('hover', hover, 'yaw target', s.object_yaw)
m = robo.move_to(hover, gripper=1.0, arm=0, target_yaw=s.object_yaw, step_clip=1.0*u, max_steps=15)
print('reached', m.reached, 'dist', m.final_dist, 'final', m.final_xyz, 'steps', m.steps_used)
print('angle_reached', m.angle_reached, 'err', m.angle_error, 'final_angle', m.final_angle)
s = robo.state(0)
print('tip', s.tip_pos, 'euler', s.tip_euler, 'jaw', s.jaw_opening, 'steps_left', s.steps_left)
print('grasp now', s.grasp_point, 'obj', s.object_pos)