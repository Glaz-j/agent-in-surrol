u = 0.05
g1 = np.array(s1.grasp_point)
high = g1[2] + 3 * u
hover1 = g1 + np.array([0, 0, 0.1])
hover0 = [s0.grasp_point[0], 0.016, 3.725]
print(robo.move_to_both(hover0, 1, hover1, 1, target_angle0=s0.object_yaw + math.pi, target_angle1=s1.object_yaw, step_clip=min(0.01 * robo.world_scale, 0.05 * 1.15), max_steps=8))