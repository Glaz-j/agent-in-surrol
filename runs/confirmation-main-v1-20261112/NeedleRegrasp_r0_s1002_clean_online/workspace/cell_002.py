u=0.01*s0.world_scale
handoff0=np.array(s0.grasp_point)
handoff1=np.array(s1.grasp_point)
hover1=handoff1+np.array([0,0,0.16*u])
print('handoff travel',robo.move_to_both(handoff0.tolist(),-1,hover1.tolist(),1,target_angle0=-math.pi/6,target_angle1=-math.pi/6,step_clip=0.5*u,max_steps=14))
print(robo.state(0)); print(robo.state(1))