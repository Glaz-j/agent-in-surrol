u = 0.01*robo.world_scale  # 0.05
s0 = robo.state(0); s1 = robo.state(1)
pp = list(s0.place_point)
print('place_point', pp, 'u', u)
r = robo.move_to_both(pp, -1.0, [2.926, -0.12, 3.70], +1.0,
                      step_clip=1.0*u, max_steps=9, tol=0.002)
print('arm0:', r.first)
print('arm1:', r.second)
def dump(a):
    s = robo.state(a)
    print(f"--- arm {a} --- step {s.step} left {s.steps_left}")
    for f in ['tip_pos','tip_euler','jaw_opening','object_pos','object_yaw','grasp_point',
              'achieved_goal','desired_goal','goal_dist','holding','success','terminated','truncated','place_point']:
        print(f"  {f}: {getattr(s,f)}")
    return s
a0 = dump(0); a1 = dump(1)
print('done', robo.done)