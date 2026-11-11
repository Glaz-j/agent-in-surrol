u=0.01*s0.world_scale
p0=np.array(s0.grasp_point); p1=np.array(s1.grasp_point); pitch=-math.pi/6
print('handoff travel',robo.move_to_both(p0.tolist(),-1,(p1+np.array([0,0,0.16*u])).tolist(),1,target_angle0=pitch,target_angle1=pitch,step_clip=0.5*u,max_steps=14))
print(robo.state(0)); print(robo.state(1))