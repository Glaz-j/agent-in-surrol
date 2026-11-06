u=.01*s0.world_scale
p0=np.array(s0.grasp_point); p1=np.array(s1.grasp_point)
print('Handoff positioning; expected 10-12 steps, then close, release, retreat and deliver.')
print(robo.move_to_both(p0.tolist(),-1,(p1+[0,0,.16*u]).tolist(),1,target_angle0=-math.pi/6,target_angle1=-math.pi/6,step_clip=.5*u,max_steps=14))
print(robo.state(0)); print(robo.state(1))