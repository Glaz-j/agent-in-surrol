u=.01*s0.world_scale
p0=np.array(s0.grasp_point); p1=np.array(s1.grasp_point)
hover=p1+np.array([0,0,.16*u])
print('handoff targets',p0,hover)
print(robo.move_to_both(p0,-1,hover,1,target_angle0=-math.pi/6,target_angle1=-math.pi/6,step_clip=.5*u,max_steps=12))
print(robo.state(0)); print(robo.state(1))