u = 0.01 * robo.world_scale
gr = robo.set_gripper(False, arm=0, steps=3)
print('open psm1:', gr)
s0 = robo.state(0)
print('after open: A0 tip', s0.tip_pos, 'holding', s0.holding, '| A1 holding', robo.state(1).holding)
tgt = [s0.tip_pos[0] - 0.06, s0.tip_pos[1], s0.tip_pos[2]]
m = robo.move_to(tgt, +1.0, arm=0, step_clip=0.4*u, max_steps=6)
print('psm1 retreat -x:', m)
s0 = robo.state(0); s1 = robo.state(1)
show(s0, 'A0'); show(s1, 'A1')
print('holding0=', s0.holding, 'holding1=', s1.holding, 'goal_dist=', s0.goal_dist)