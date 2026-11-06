g1b=np.array(robo.state(1).grasp_point)
print(robo.move_to(g1b,1,arm=1,target_yaw=robo.state(1).object_yaw,step_clip=.05,max_steps=4))
print(robo.set_gripper(True,arm=1,steps=5))
print(robo.state(1))