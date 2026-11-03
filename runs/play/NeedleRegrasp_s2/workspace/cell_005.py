u = 0.01 * robo.world_scale
s1 = robo.state(1)
tip = s1.tip_pos; ach = s1.achieved_goal; des = s1.desired_goal
tgt = s1.place_point
calc = [tip[0]+(des[0]-ach[0]), tip[1]+(des[1]-ach[1]), tip[2]+(des[2]-ach[2])]
print('carry target place_point', tgt, ' calc', calc)
m = robo.move_to(list(tgt), -1.0, arm=1, step_clip=0.5*u, max_steps=10)
print('carry:', m)
s0 = robo.state(0); s1 = robo.state(1)
show(s1, 'A1')
print('goal_dist=', s1.goal_dist, 'holding1=', s1.holding, 'terminated=', s1.terminated, 'success=', s1.success, 'left=', s1.steps_left)