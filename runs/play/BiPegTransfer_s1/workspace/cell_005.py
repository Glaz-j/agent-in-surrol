u = 0.01 * robo.world_scale
grip = robo.set_gripper(True, arm=0, steps=4)
print('close: jaw', grip.jaw_opening_start, '->', grip.jaw_opening_final, 'blocked', grip.jaws_blocked, 'constraint', grip.grasp_constraint, 'steps', grip.steps_used)
s = robo.state(0)
g = s.grasp_point
lift = [g[0], g[1], g[2] + 3.0*u]
m = robo.move_to(lift, gripper=-1.0, arm=0, step_clip=0.5*u, max_steps=10)
print('lift reached', m.reached, 'dist', m.final_dist, 'final', m.final_xyz, 'steps', m.steps_used)
s = robo.state(0)
print('holding?', s.holding, 'jaw', s.jaw_opening, 'obj', s.object_pos, 'grasp', s.grasp_point)
print('tip', s.tip_pos, 'achieved', s.achieved_goal, 'goal_dist', s.goal_dist, 'steps_left', s.steps_left)