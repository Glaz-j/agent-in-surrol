u = 0.05
g1 = np.array(s1.grasp_point)
g0 = np.array(s0.grasp_point)
carry1 = g1 + np.array([0, 0.23398, 0.15])
hover0 = g0 + np.array([0, 0.23398, 0])
hover0[2] = 3.725
hover1 = g1 + np.array([0, 0, 0.1])
a0 = s0.object_yaw + math.pi
a1 = s1.object_yaw
print('parallel approach', pl_both(hover0.tolist(), 1, hover1.tolist(), 1, target_angle0=a0, target_angle1=a1, step_clip=0.05, max_steps=8))