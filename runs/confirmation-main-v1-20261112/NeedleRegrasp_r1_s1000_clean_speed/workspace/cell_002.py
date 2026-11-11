s0 = robo.state(0)
s1 = robo.state(1)
u = 0.01 * s0.world_scale
p0 = np.array(s0.grasp_point)
p1 = np.array(s1.grasp_point)
print('Handoff alignment; estimated 11 steps, then descend/close/release and delivery ~20 more.')
print(robo.move_to_both(p0.tolist(), -1, (p1 + [0, 0, 0.16 * u]).tolist(), 1, target_angle0=-math.pi / 6, target_angle1=-math.pi / 6, step_clip=min(0.01 * robo.world_scale, 0.5 * u * 1.3), max_steps=14))
print(robo.state(0))
print(robo.state(1))