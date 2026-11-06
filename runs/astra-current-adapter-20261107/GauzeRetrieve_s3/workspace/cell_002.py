print('close',robo.set_gripper(True,steps=4))
high=g[2]+3.5*u
print('lift',robo.move_to([g[0],g[1],high],gripper=-1,max_steps=11))
print('lift state',robo.state())