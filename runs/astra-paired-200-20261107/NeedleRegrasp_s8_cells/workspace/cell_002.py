s0=robo.state(0); s1=robo.state(1)
u=.01*s0.world_scale
handoff0=np.array(s0.grasp_point); hover1=np.array(s1.grasp_point); hover1[2]+=.16*u
print(robo.move_to_both(handoff0.tolist(),-1,hover1.tolist(),1,target_angle0=-math.pi/6,target_angle1=-math.pi/6,step_clip=.5*u,max_steps=16))
print(robo.state(0)); print(robo.state(1))