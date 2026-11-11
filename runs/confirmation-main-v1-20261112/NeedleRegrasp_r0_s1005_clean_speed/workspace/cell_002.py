u = 0.01 * s0.world_scale
p0 = np.array(s0.grasp_point)
p1 = np.array(s1.grasp_point)
p1[2] += 0.16 * u
print('handoff travel', p0, p1)
print(robo.move_to_both(p0.tolist(), -1, p1.tolist(), 1, target_angle0=-math.pi / 6, target_angle1=-math.pi / 6, step_clip=min(0.01 * robo.world_scale, 0.5 * u * 1.3), max_steps=15))
print(robo.state(0))
print(robo.state(1))