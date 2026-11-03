s0 = robo.state(0)
s1 = robo.state(1)
print('task', robo.task, 'scale', robo.world_scale, 'n_arms', robo.n_arms, 'done', robo.done)
u = 0.01 * s0.world_scale
print('u =', u)
for name, s in (('arm0', s0), ('arm1', s1)):
    print('---', name)
    print(' tip', s.tip_pos, 'euler', s.tip_euler, 'jaw', s.jaw_opening)
    print(' obj', s.object_pos, 'obj_yaw', s.object_yaw, 'holding', s.holding)
    print(' grasp', s.grasp_point, 'place', s.place_point)
    print(' ach', s.achieved_goal, 'des', s.desired_goal, 'gd', s.goal_dist)
    print(' step', s.step, 'left', s.steps_left)
g0, g1 = s0.grasp_point, s1.grasp_point
print('g1-g0', [g1[i]-g0[i] for i in range(3)])
print('obj-grasp0', [s0.object_pos[i]-g0[i] for i in range(3)])
print('yaw diff', s0.object_yaw - s1.object_yaw)
print('tip_to_achieved0', s0.tip_to_achieved)