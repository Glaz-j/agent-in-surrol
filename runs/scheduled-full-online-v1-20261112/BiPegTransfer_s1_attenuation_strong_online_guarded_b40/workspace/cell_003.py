s0=robo.state(0)
g=np.array(s0.grasp_point)
print(robo.move_to(g.tolist(),1,arm=0,target_yaw=s0.object_yaw+math.pi,step_clip=0.025,max_steps=9))
print(robo.state(0))