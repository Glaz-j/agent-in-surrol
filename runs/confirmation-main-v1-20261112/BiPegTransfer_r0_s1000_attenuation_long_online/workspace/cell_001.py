s0=robo.state(0); s1=robo.state(1)
print(s0); print(s1)
u=.01*s0.world_scale
g0=np.array(s0.grasp_point); g1=np.array(s1.grasp_point)
print('span',g0-g1)