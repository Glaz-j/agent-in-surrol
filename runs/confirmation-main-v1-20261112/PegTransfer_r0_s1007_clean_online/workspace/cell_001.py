s=robo.state(); print(s)
u=0.01*s.world_scale
g=np.array(s.grasp_point); p=np.array(s.place_point); high=g[2]+3.5*u
yaw=s.object_yaw
print('Plan: hover/turn ~12, descent ~9, close 4, lift 9, carry ~12, release 6; use full-speed empty travel and 0.04 carry to fit.')