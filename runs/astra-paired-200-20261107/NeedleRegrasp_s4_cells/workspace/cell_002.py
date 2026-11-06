u=.01*s0.world_scale
p0=np.array(s0.grasp_point); p1=np.array(s1.grasp_point)
hover=p1+np.array([0,0,.16*u])
print('handoff positioning: arm0 carries to midline; arm1 approaches above receiving point')
print(robo.move_to_both(p0.tolist(),-1,hover.tolist(),1,target_angle0=-math.pi/6,target_angle1=-math.pi/6,step_clip=.5*u,max_steps=14))
print(robo.state(0)); print(robo.state(1))