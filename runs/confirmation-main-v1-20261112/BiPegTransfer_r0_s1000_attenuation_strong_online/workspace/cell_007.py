gnew=np.array(robo.state(0).grasp_point)
print(robo.move_to([gnew[0],gnew[1],3.72],1,arm=0,step_clip=.05,max_steps=1))
print(robo.move_to(gnew.tolist(),1,arm=0,step_clip=.025,max_steps=2))
print(robo.set_gripper(True,arm=0,steps=3)); print(robo.state(0))