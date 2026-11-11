print('Close',robo.set_gripper(True,steps=4))
print('Lift',robo.move_to([g[0],g[1],high],gripper=-1,step_clip=0.4*u,max_steps=11))
print(robo.state())