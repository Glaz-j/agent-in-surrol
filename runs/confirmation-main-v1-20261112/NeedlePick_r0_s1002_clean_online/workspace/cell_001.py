s = robo.state(); print(s)
u = 0.01*s.world_scale
g = np.array(s.grasp_point); goal = np.array(s.place_point)
yaw = s.object_yaw
# Equivalent needle alignment nearest initial jaw yaw.
yaw += round((s.tip_euler[2]-yaw)/math.pi)*math.pi
print('Plan: hover/align ~6, descent ~9, close 4, lift ~9, transport ~3 steps')
print(robo.move_to(g + [0,0,2.5*u], gripper=1, target_yaw=yaw, step_clip=0.8*u, max_steps=10))