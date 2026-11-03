u = 0.01 * robo.world_scale
s0 = robo.state(0); s1 = robo.state(1)
gA = s0.achieved_goal
tgt1 = s1.grasp_point
dy = tgt1[1] - gA[1]
tip0 = s0.tip_pos
p1 = [tip0[0], tip0[1] + dy, tip0[2]]
hover = [tgt1[0], tgt1[1], min(tgt1[2] + 2.5*u, 3.715)]
print('plan: drag psm1 ->', p1, ' dy=', dy)
print('plan: hover psm2 ->', hover, ' pitch target=-0.5236')
res = robo.move_to_both(p1, -1.0, hover, +1.0, target_angle1=-0.5236, step_clip=0.5*u, max_steps=14)
print('A0 move:', res.first)
print('A1 move:', res.second)
s0 = robo.state(0); s1 = robo.state(1)
show(s0, 'A0'); show(s1, 'A1')