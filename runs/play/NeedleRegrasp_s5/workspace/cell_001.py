s0 = robo.state(0); s1 = robo.state(1)
for s in (s0, s1):
    print('--- arm', s.arm)
    print('tip', s.tip_pos, 'euler', s.tip_euler, 'jaw', s.jaw_opening)
    print('object_pos', s.object_pos, 'object_yaw', s.object_yaw)
    print('grasp_point', s.grasp_point, 'place', s.place_point)
    print('achieved', s.achieved_goal, 'desired', s.desired_goal, 'goal_dist', s.goal_dist)
    print('holding', s.holding, 'step', s.step, 'steps_left', s.steps_left, 'n_arms', s.n_arms, 'world_scale', s.world_scale)
print('task', robo.task, 'done', robo.done)