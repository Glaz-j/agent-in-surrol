u = 0.01 * robo.world_scale
s = robo.state(0)
print('place', s.place_point, 'desired', s.desired_goal, 'grasp', s.grasp_point, 'tip', s.tip_pos, 'obj', s.object_pos, 'holding', s.holding)
off = [s.tip_pos[i] - s.grasp_point[i] for i in range(3)]
tgt = [s.place_point[0] + off[0], s.place_point[1] + off[1], s.tip_pos[2]]
print('carry target', tgt, 'off', off)
m = robo.move_to(tgt, gripper=-1.0, arm=0, step_clip=0.7*u, max_steps=12)
print('carry reached', m.reached, 'dist', m.final_dist, 'final', m.final_xyz, 'steps', m.steps_used)
s = robo.state(0)
print('holding', s.holding, 'tip', s.tip_pos, 'obj', s.object_pos, 'grasp', s.grasp_point)
print('achieved', s.achieved_goal, 'desired', s.desired_goal, 'goal_dist', s.goal_dist, 'steps_left', s.steps_left)
print('base err', [s.object_pos[i]-s.desired_goal[i] for i in range(3)])