hover=g+np.array([0,0,2*u])
print(robo.move_to(hover.tolist(),1,target_yaw=yaw+math.pi,step_clip=u,max_steps=15))
print(robo.state())