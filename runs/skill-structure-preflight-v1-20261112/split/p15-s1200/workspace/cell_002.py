s0 = robo.state(0)
s1 = robo.state(1)
u = 0.01 * s0.world_scale
p0 = np.array(s0.grasp_point)
p1 = np.array(s1.grasp_point)
print('Handoff alignment; estimated 11 steps, then descend/close/release and delivery ~20 more.')
sl_call_3292cc3d1507cf23(p0, u, p1)
print(robo.state(0))
print(robo.state(1))