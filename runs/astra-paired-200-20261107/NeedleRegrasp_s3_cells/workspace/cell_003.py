g1=robo.state(1).grasp_point
print('descend',robo.move_to(g1,1,arm=1,target_pitch=-math.pi/6,step_clip=0.5*u,max_steps=4))
print('new jaw close',robo.set_gripper(True,arm=1,steps=3))
print(robo.state(1))