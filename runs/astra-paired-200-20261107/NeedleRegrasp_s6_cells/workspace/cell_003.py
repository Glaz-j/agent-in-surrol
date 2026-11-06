g=np.array(robo.state(1).grasp_point); hover=g.copy(); hover[2]+=.008
print(robo.move_to(hover.tolist(),1,arm=1,target_pitch=-math.pi/6,step_clip=.025,max_steps=4))
print(robo.move_to(g.tolist(),1,arm=1,step_clip=.015,max_steps=3))
print(robo.set_gripper(True,arm=1,steps=4)); print(robo.state(1))