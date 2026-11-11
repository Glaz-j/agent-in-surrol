s0=robo.state(0); p=np.array(s0.grasp_point)
print(robo.move_to([p[0],p[1],3.61],1,arm=1,target_yaw=s0.object_yaw+math.pi,step_clip=.05,max_steps=2))
print(robo.move_to(p.tolist(),1,arm=1,target_yaw=s0.object_yaw+math.pi,step_clip=.04,max_steps=3))
print(robo.state(1))