s = robo.state()
print(s)
u = .01*s.world_scale
g = np.array(s.grasp_point)
p = np.array(s.place_point)
high = g[2] + 3.5*u
print('Plan: hover ~12, descent ~9, grip 4, lift ~9, carry ~12, release 6; use full-speed empty travel and .04 carry to fit 50.')
print(robo.move_to([g[0],g[1],g[2]+2.5*u],gripper=1,target_yaw=s.object_yaw,step_clip=u,max_steps=14))