print('Retry close',robo.set_gripper(True,steps=3))
print('Retry lift',robo.move_to([g2[0],g2[1],high],gripper=-1,step_clip=u,max_steps=4))
print(robo.state())