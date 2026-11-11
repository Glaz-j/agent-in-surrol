s = robo.state()
print(s)
u = 0.01*s.world_scale
g = np.array(s.grasp_point)
p = np.array(s.place_point)
high = g[2] + 3.5*u
yaw = s.object_yaw + math.pi
print('Plan: hover/align ~12, descend ~9, close 4, lift ~9, transport ~12, release 6; use faster empty traversal and 0.025 descent to fit.')
print(robo.move_to([g[0],g[1],g[2]+2.0*u], gripper=1, target_yaw=yaw, step_clip=u, max_steps=14))