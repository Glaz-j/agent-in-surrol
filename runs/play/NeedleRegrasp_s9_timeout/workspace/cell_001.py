s0 = robo.state(0); s1 = robo.state(1)
F = ['step','steps_left','tip_pos','tip_euler','jaw_opening','object_pos','object_yaw','grasp_point','achieved_goal','desired_goal','goal_dist','holding','success','terminated','truncated','world_scale','place_point','arm','n_arms']
for nm,s in [('S0',s0),('S1',s1)]:
    print(nm, {k: getattr(s,k) for k in F})
print('task:', robo.task, '| ws:', robo.world_scale, '| n_arms:', robo.n_arms, '| done:', robo.done)
print('attrs:', [a for a in dir(robo) if not a.startswith('__')])