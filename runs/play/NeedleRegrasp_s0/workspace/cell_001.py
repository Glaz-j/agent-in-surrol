def dump(a):
    s = robo.state(a)
    print(f"--- arm {a} ---")
    for f in ['step','steps_left','tip_pos','tip_euler','jaw_opening','object_pos','object_yaw',
              'grasp_point','achieved_goal','desired_goal','goal_dist','holding','success',
              'terminated','truncated','place_point','arm','n_arms']:
        print(f"  {f}: {getattr(s,f)}")
    return s
print('task', robo.task, 'n_arms', robo.n_arms, 'world_scale', robo.world_scale, 'done', robo.done)
s0 = dump(0)
s1 = dump(1)
u = 0.01*robo.world_scale
print('u =', u)
print('attrs:', [a for a in dir(robo) if not a.startswith('_')])