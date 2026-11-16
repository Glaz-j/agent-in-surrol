u = 0.05
g0 = np.array(s0.grasp_point)
g1 = np.array(s1.grasp_point)
high = g1[2] + 3 * u
handoff1 = np.array([g1[0], -0.025, high])
hover0 = g0 + (handoff1 - g1)
hover0[2] = 3.724
hover1 = g1 + np.array([0, 0, 0.1])
print('plan high', high, 'handoff', handoff1, 'hover', hover0)
print(robo.move_to_both(hover0.tolist(), 1, hover1.tolist(), 1, target_angle0=s0.object_yaw + math.pi, target_angle1=s1.object_yaw, step_clip=0.05, max_steps=10))