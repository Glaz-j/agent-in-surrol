g1=np.array(robo.state(1).grasp_point)
print(robo.move_to((g1+np.array([0,0,.008])).tolist(),1,arm=1,target_pitch=-math.pi/6,step_clip=.025,max_steps=4))
print(robo.move_to(g1.tolist(),1,arm=1,target_pitch=-math.pi/6,step_clip=.015,max_steps=3))
print(robo.set_gripper(True,arm=1,steps=4)); print(robo.state(1))