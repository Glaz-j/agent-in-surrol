print(robo.move_to([g1[0],-.020,high],-1,arm=1,step_clip=.035,max_steps=4))
s0=robo.state(0); print(s0)
print(robo.move_to([s0.grasp_point[0],s0.grasp_point[1],3.72],1,arm=0,target_yaw=s0.object_yaw+math.pi,step_clip=.05,max_steps=3))