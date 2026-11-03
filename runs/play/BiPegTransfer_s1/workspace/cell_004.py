u = 0.01 * robo.world_scale
s = robo.state(0)
g = s.grasp_point
m = robo.move_to([g[0], g[1], g[2]], gripper=1.0, arm=0, target_yaw=s.object_yaw, step_clip=0.4*u, max_steps=8)
print('descend reached', m.reached, 'dist', m.final_dist, 'final', m.final_xyz, 'steps', m.steps_used, 'angle_reached', m.angle_reached)
s = robo.state(0)
print('tip', s.tip_pos, 'euler', s.tip_euler, 'jaw', s.jaw_opening, 'steps_left', s.steps_left)
print('grasp now', s.grasp_point, 'obj', s.object_pos)