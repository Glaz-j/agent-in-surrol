u = 0.05
g0 = np.array(s0.grasp_point)
g1 = np.array(s1.grasp_point)
high = g1[2] + 3 * u
handoff1 = np.array([g1[0], -0.025, high])
hover0 = g0 + (handoff1 - g1)
hover0[2] = 3.725
hover1 = g1 + np.array([0, 0, 0.08])
yaw0 = s0.object_yaw + math.pi
yaw1 = s1.object_yaw
print('plan', hover0, hover1, handoff1)
print(robo.move_to_both(hover0.tolist(), 1, hover1.tolist(), 1, target_angle0=yaw0, target_angle1=yaw1, step_clip=min(0.01 * robo.world_scale, 0.05 * 1.3), max_steps=9))
print(robo.state(1))